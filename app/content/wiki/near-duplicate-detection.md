---
title: Near-Duplicate Detection
summary: Finding pages whose content repeats other pages. Exact fingerprints, shingling and the Jaccard coefficient, estimating resemblance cheaply with MinHash sketches, banding sketches to avoid comparing every pair, simhash, and what the measures show on this site's own pages, with a two-sentence example worked through by hand.
tags: information retrieval, web crawling, duplicate detection, hashing
topic: web-crawling
---

Two sentences differ in two words:

- $d_1$ = *the crawler fetches each page and follows its links to new pages*
- $d_2$ = *the crawler fetches every page and follows its links to other pages*

A reader sees at once that they are nearly the same. A crawler's exact test, which compares hashes of the whole content, sees two unrelated documents. How can a program measure "nearly the same", and how can it do so for billions of pages without comparing every pair?

**Near-duplicate detection** is the task of finding documents whose content largely repeats other documents. The web needs it because the web repeats itself. The same news story runs on dozens of sites, the same documentation is mirrored on many servers, and the same page is reachable under several URLs. Manning, Raghavan, and Schütze (2008, §19.6) cite estimates that as many as 40 percent of web pages duplicate other pages. Each copy has a cost:

- indexing every copy wastes storage;
- following the links of every copy wastes crawling;
- showing every copy in a result list wastes the searcher's time.

That is why [[how-web-search-answers-a-query|web search]] removes duplicates before showing results. This article gives the full treatment of the methods, and later articles, such as [[monitoring-websites|monitoring websites]], build on it.

Here is the route. First we see why exact fingerprints miss the two sentences. Then we turn "nearly the same" into a number, the Jaccard coefficient of their shingle sets. Next we estimate that number cheaply with MinHash, and avoid comparing all pairs by banding the estimates. Then we meet simhash, a single short fingerprint that measures similarity by angle. Finally we test all of it on this site's own pages. The two sentences, $d_1$ and $d_2$, are worked by hand at every step.

## Exact duplicates

An exact copy can be found with a **fingerprint**: a hash of the page's content, such as 64 bits of a cryptographic hash. Two pages with different fingerprints certainly differ. Two pages with the same fingerprint are, with overwhelming probability, identical. The [[crawler-architecture|crawler]]'s "content seen?" test keeps the fingerprints of all fetched pages and checks each new page against them.

Exact fingerprints are brittle. A copy that differs only in a date, an advertisement, or a navigation menu gets an entirely different hash. The two example sentences, which share ten of their twelve words, have unrelated fingerprints, so an exact test calls them different documents. Broder, Glassman, Manasse, and Zweig (1997) found many such near-copies in a large web crawl, and exact matching alone misses them. What is needed is a measure that changes a little when the text changes a little.

## Shingling

**Shingling** (Broder, Glassman, Manasse, and Zweig, 1997) compares documents by their overlapping word sequences. The idea in one sentence: two documents that share most of their short phrases share most of their text. The **$k$-shingles** of a document are its sequences of $k$ consecutive words. Manning, Raghavan, and Schütze (2008, §19.6) illustrate with $k = 4$: the document *a rose is a rose is a rose* has three distinct 4-shingles, *a rose is a*, *rose is a rose*, and *is a rose is*. Each document is represented by its set of shingles, and two documents are compared with the **Jaccard coefficient** of their sets:

$$J(S_1, S_2) = \frac{\lvert S_1 \cap S_2 \rvert}{\lvert S_1 \cup S_2 \rvert}.$$

Here $S_1$ and $S_2$ are the two shingle sets: the coefficient is the number of shingles they share divided by the number in either. Identical documents score 1 and documents with no shingles in common score 0. Pages whose coefficient exceeds a threshold, such as 0.9, are treated as near-duplicates.

### The running example

**Check your understanding.** The two sentences share 10 of their 12 words. Before counting, predict the Jaccard coefficient of their sets of 3-shingles. Is it nearer 0.8 or 0.3?

Nearer 0.3; it is exactly 1/3. Each sentence has twelve words and so ten 3-shingles. Together they have 15 distinct shingles, listed here in alphabetical order and numbered for use in the next section:

| # | Shingle | In $d_1$ | In $d_2$ |
|---|---|---|---|
| 0 | and follows its | yes | yes |
| 1 | crawler fetches each | yes | |
| 2 | crawler fetches every | | yes |
| 3 | each page and | yes | |
| 4 | every page and | | yes |
| 5 | fetches each page | yes | |
| 6 | fetches every page | | yes |
| 7 | follows its links | yes | yes |
| 8 | its links to | yes | yes |
| 9 | links to new | yes | |
| 10 | links to other | | yes |
| 11 | page and follows | yes | yes |
| 12 | the crawler fetches | yes | yes |
| 13 | to new pages | yes | |
| 14 | to other pages | | yes |

Five shingles are shared and the union has 15, so $J(d_1, d_2) = 5/15 = 1/3$. The documents share 10 of 12 words, yet their resemblance is only a third.

Why so low? Each changed word destroys every shingle that contains it, which is up to $k$ shingles. With $k = 3$, two changed words remove five of each sentence's ten shingles. On a sentence this short the effect is drastic. On a page of 2,000 words, the same two edits would remove at most 6 of about 2,000 shingles, and the coefficient would stay near 1. Shingling measures how much text two documents share in the same order, and short documents are fragile under it.

### The choice of $k$

How long should a shingle be? A second pair shows the effect. Take $d_3$ = *a rose is a rose is a rose*, the textbook's sentence, and $d_4$ = *a rose is a flower which is a rose*, with $k = 3$. The document $d_3$ has 3 distinct shingles and $d_4$ has 7. They share 3 (*a rose is*, *rose is a*, *is a rose*), and their union has 7, so $J = 3/7 \approx 0.43$. With $k = 2$ the coefficient is $3/6 = 0.5$.

Shorter shingles make documents look more alike, since short word sequences are common to many texts. Longer ones make the test stricter. Values of $k$ from about 4 to 10 words are typical.

## Estimating resemblance with MinHash

The Jaccard coefficient is the right measure, but computing it exactly means comparing the full shingle sets of every pair of pages. For billions of pages that is out of the question. Broder (1997) showed how to estimate the coefficient from a small, fixed-size **sketch** of each document.

Here is the idea in one sentence: shuffle all the shingles at random, and the chance that both documents have the same shingle first is exactly their Jaccard coefficient. A hash function does the shuffling.

**The formal version.** Apply a random hash function $h$ to every shingle of both documents and take the minimum hash value of each set. The probability that the two minimums are equal is exactly the Jaccard coefficient:

$$P\left[\min_{s \in S_1} h(s) = \min_{s \in S_2} h(s)\right] = J(S_1, S_2).$$

The argument takes three steps.

1. Look at the shingle $s^*$ with the smallest hash value in the whole union $S_1 \cup S_2$. Since $h$ is random, every shingle of the union is equally likely to be $s^*$.
2. If $s^*$ is in both sets, it is the minimum of each, so the two minimums are equal.
3. If $s^*$ is in only one set, it is the minimum of that set but absent from the other, whose minimum is some larger value. The minimums differ.

So the minimums agree exactly when $s^*$ falls in the intersection, which happens with probability $\lvert S_1 \cap S_2 \rvert / \lvert S_1 \cup S_2 \rvert$. In the running example, $s^*$ is one of 15 shingles, and the minimums agree when it is one of the 5 shared ones.

Strictly, "equally likely" holds for a random reordering (a permutation) of the shingles, which is the setting of Manning, Raghavan, and Schütze (2008, §19.6). A practical hash function only approximates one.

### MinHash by hand

To see the procedure on real numbers, number the 15 shingles as in the table. Use hash functions of the form $h(x) = (a x + b) \bmod 17$, where $x$ is the shingle's number and $a$ and $b$ are constants. Because 17 is prime and $a$ is not a multiple of it, each such function sends the 15 numbers to 15 different values. It therefore acts as a reordering of the shingles. Six functions give:

| $a$ | $b$ | Min over $d_1$ (shingle) | Min over $d_2$ (shingle) | Agree? |
|---|---|---|---|---|
| 1 | 0 | 0 (0) | 0 (0) | yes |
| 3 | 5 | 3 (5) | 0 (4) | no |
| 5 | 2 | 0 (3) | 1 (10) | no |
| 7 | 11 | 0 (13) | 2 (6) | no |
| 11 | 3 | 0 (9) | 1 (6) | no |
| 13 | 8 | 4 (1) | 0 (2) | no |

For the second row, $h(4) = (3 \cdot 4 + 5) \bmod 17 = 0$, so shingle 4, *every page and*, has the smallest value in the union. It belongs only to $d_2$, so $d_2$'s minimum is 0, while $d_1$'s smallest value is 3, from shingle 5. The first row is the identity ordering: shingle 0 is shared, so both minimums are 0.

The six functions agree once, an estimate of $1/6 \approx 0.17$ for a true value of $1/3$. That is not a flaw in the argument. Each function gives one yes-or-no answer, and six coin-like answers cannot pin down a probability. How many are enough?

### How many hash functions

With $m$ independent hash functions, the sketch of a document is its list of $m$ minimum values. The estimate of $J$ is the fraction of positions where two sketches agree. Each position agrees with probability $J$, independently of the others. So the number of agreements has a [[binomial-distribution|binomial distribution]] with $m$ trials and success probability $J$. Its mean is $mJ$ and its variance is $mJ(1-J)$. Dividing by $m$, the estimate has mean $J$, so it is unbiased, and standard error

$$\sqrt{\frac{J(1-J)}{m}}.$$

**Check your understanding.** For the running example, is a sketch of 50 values enough to estimate $J = 1/3$ with a standard error below 0.05? Is 100?

Fifty is not: the standard error is 0.067. One hundred is, just: 0.047. For comparison, $m = 10$ gives 0.149 and $m = 200$ gives 0.033 (all rounded to three places). Because the error shrinks with $\sqrt{m}$, halving it takes four times as many hash functions. The figure shows 30 independent runs of the estimate, each with its own random hash functions, as $m$ grows.

{{figure: minhash-convergence.svg | MinHash estimates of the Jaccard coefficient of the two example sentences, 30 runs with different random hash functions. Notice that the middle half of the runs (shaded) narrows around the true value of 1/3 as the number of hash functions grows, and stays roughly within one standard error of it (dashed). With one hash function the estimate can only be 0 or 1.}}

At $m = 200$, the median estimate over the 30 runs was 0.333 and the middle half of the runs lay between 0.315 and 0.345. Manning, Raghavan, and Schütze (2008, §19.6) use sketches of 200 values. A page of thousands of words is reduced to 200 numbers, and comparing two pages costs 200 comparisons regardless of their length. The sketch size depends on the precision wanted, not on the length of the documents.

### Avoiding all pairs

Sketches make each comparison cheap, but there are still too many comparisons. Comparing all pairs is quadratic: a billion pages make about $5 \times 10^{17}$ pairs. Large systems avoid it by grouping sketches that share values, so that only pages likely to be similar are compared at all. Hashing groups of sketch positions together is a form of **locality-sensitive hashing**.

One common scheme cuts the sketch of $m$ values into $b$ **bands** of $r$ values each, with $m = br$. Each band is hashed as a whole. Two pages become a candidate pair if they match in every value of at least one band. The probability of that follows from the agreement probability of a single position:

- one band matches in all $r$ positions with probability $J^r$;
- it fails to match with probability $1 - J^r$;
- all $b$ bands fail with probability $(1 - J^r)^b$, since the bands use different hash functions;
- so the pair is compared with probability $1 - (1 - J^r)^b$.

With a 200-value sketch in 20 bands of 10, a pair with $J = 0.9$ is compared with probability 0.9998 and a pair with $J = 0.5$ with probability 0.019. The running example's pair, at $J = 1/3$, is compared with probability 0.0003, so it would almost never be examined. The choice of $b$ and $r$ moves the threshold at which pairs start being compared, roughly to $(1/b)^{1/r}$.

**Check your understanding.** A system wants to catch pairs that share about half their shingles, $J = 0.5$. With the same 200 values, should it use 20 bands of 10 or 40 bands of 5?

Forty bands of 5. Shorter bands are easier to match in full, and there are more chances to match one. Such a pair is compared with probability 0.72 under 40 bands of 5, against 0.019 under 20 bands of 10. The price is more candidate pairs at low similarity: even the running example's pair, at $J = 1/3$, is compared with probability 0.15.

{{figure: banding-s-curves.svg | Probability that a pair of pages is compared, as a function of its Jaccard coefficient, for a 200-value sketch cut into bands in three ways. Notice how steeply each curve rises around its threshold: about 0.48 for 40 bands of 5, 0.74 for 20 bands of 10, and 0.89 for 10 bands of 20. Pairs well below the threshold are almost never compared.}}

## Simhash

MinHash needs a sketch of 200 values per page. Could one short fingerprint do the job? A different fingerprint, **simhash** (Charikar, 2002), maps each document's weighted features to a single short bit string. It does so in such a way that documents with high [[cosine-similarity|cosine similarity]] get strings that differ in few bits. Manku, Jain, and Das Sarma (2007, §2) describe the computation for web pages:

1. Extract the page's features, such as its words, each with a weight, such as its count.
2. Hash each feature to an $f$-bit value, with $f = 64$ for example.
3. Keep $f$ running totals, all starting at zero. For each feature and each bit position $i$, add the feature's weight to total $i$ if bit $i$ of the feature's hash is 1, and subtract it if the bit is 0.
4. Bit $i$ of the simhash is 1 if total $i$ is positive, and 0 otherwise.

Each feature votes on every bit, with a strength equal to its weight. Two documents that share most of their features share most of the votes, so most of their totals have the same sign.

### Simhash by hand

Back to $d_1$. Take its words as features, each with weight 1, and hash each of its 12 words to 64 bits by taking the first 64 bits of its MD5 hash. The first 8 bits of each word's hash, and the resulting totals, are:

| Word | Bits 1 to 8 |
|---|---|
| and | 10111110 |
| crawler | 11001101 |
| each | 10010011 |
| fetches | 11111110 |
| follows | 11010011 |
| its | 01011000 |
| links | 10000000 |
| new | 00100010 |
| page | 01110001 |
| pages | 10110011 |
| the | 10001111 |
| to | 00000001 |
| **total** | +4 −2 −2 +2 −2 −4 +2 +2 |
| **simhash bits** | 1 0 0 1 0 0 1 1 |

In the first position, 8 of the 12 words have a 1 and 4 have a 0, so the total is $8 - 4 = +4$ and the bit is 1. In the second, 5 words have a 1 and 7 a 0, so the total is $-2$ and the bit is 0. The same procedure over all 64 bits gives $d_1$ the fingerprint `93264c674404019d` in hexadecimal and $d_2$ the fingerprint `91060e274484039d`.

### Bits that agree, and angles

The two fingerprints differ in 7 of their 64 bits. Is that few? Charikar (2002, §3) showed why the number of differing bits measures similarity, and what to compare it with.

The picture is a random plane through the origin. Two document vectors make an angle $\theta$. A random plane passes between them with probability $\theta / \pi$, and only then do they fall on opposite sides of it. If a bit is computed as the sign of the projection of a document's feature vector onto a random direction, the bit therefore agrees with probability

$$P[\text{bit agrees}] = 1 - \frac{\theta}{\pi}.$$

Hashing each feature to $\pm 1$ in every bit position, as step 3 does, is projection onto a random direction whose coordinates are $\pm 1$ rather than normally distributed. So the formula holds approximately.

Now the check on the example. The word-count vectors of $d_1$ and $d_2$ share 10 of their 12 words, each with count 1. Their cosine similarity is $10/12 = 0.833$, and the angle between them is 33.6 degrees. The formula predicts that $1 - 33.6/180 = 0.814$ of the bits agree. The observed fraction, $57/64 = 0.891$, is within the variation expected from 64 random bits, whose standard deviation here is about 0.049.

**Check your understanding.** The sentence $d_3$ (*a rose is a rose is a rose*) shares no words with $d_1$. About how many of the 64 bits of their fingerprints should agree?

About half, 32. With no words in common, the vectors are at 90 degrees, and $1 - 90/180 = 0.5$. A reader might expect unrelated documents to agree in almost no bits, but disagreement in every bit would mean opposite vectors, not unrelated ones. The actual fingerprints differ in 37 bits, so 27 of 64 agree, 0.42.

Manku, Jain, and Das Sarma (2007) used 64-bit simhash fingerprints to detect near-duplicates among 8 billion web pages. They treated two pages as near-duplicates if their fingerprints differed in at most 3 bit positions. By the formula above, 3 of 64 bits are expected to differ when the angle is $3/64 \times 180 \approx 8.4$ degrees, a cosine similarity near 0.99. The threshold is aimed at pages that are very similar indeed.

It is not a sharp cut at that angle. With only 64 bits, pages somewhat further apart sometimes fall within 3 bits, and pages somewhat closer sometimes do not. A single 64-bit fingerprint per page is far more compact than a sketch of 200 values, at the cost of a coarser measure of similarity.

### Shingles or simhash

The two methods measure different things. The Jaccard coefficient of shingle sets is sensitive to word order and to every edit, as the running example showed. Simhash over words ignores order, and a short edit to a long page moves the cosine similarity only slightly. A page whose paragraphs have been rearranged keeps nearly the same simhash. Its shingle set, by contrast, changes at every boundary between moved paragraphs.

## Duplicates on this site

The two sentences were built to be similar. What do the measures say about real pages that were never meant to be? The pages fetched in the [[crawler-architecture|crawl of this site]] were tested the same way. No two of the 82 pages, crawled before this topic was written, had the same exact fingerprint. For 2,000 randomly sampled pairs of pages, out of 3,321 possible, the 4-shingle Jaccard coefficient was:

| Text compared | Mean | Maximum |
|---|---|---|
| Whole page, including navigation and footer | 0.007 | 0.042 |
| Main content only | 0.005 | 0.036 |

The site has no near-duplicates, as expected for a set of distinct articles. The most similar sampled pair was two topic pages, [[boolean-retrieval|Boolean Retrieval]] and [[text-processing-and-indexing|Text Processing and Indexing]], which share structural phrases such as their section headings. Their exact coefficient on main content was 0.036. A 200-value MinHash sketch estimated it as 0.045, within the expected error of about 0.013.

The navigation and footer raised the similarity of pairs only slightly on average, because they are short compared with the articles. Other sites are not built that way. On pages with long menus, sidebars and footers and short main content, such as product listings, shared boilerplate can make unrelated pages look alike. Extracting the main content before fingerprinting is then important. It is also the basis of the change detection in [[monitoring-websites|monitoring websites]].

The worked examples above are computed by `tools/experiments/crawling/nearduplicate_math.py` in the site repository, and the site measurements by `sitecrawl.py` in the same folder.

## What we have learned

Shingling turns "nearly the same" into the Jaccard coefficient of $k$-word sequences, which scored the two sentences only 1/3 because every edit destroys up to $k$ shingles. MinHash estimates the coefficient from a fixed-size sketch, with standard error $\sqrt{J(1-J)/m}$, and banding the sketch compares only likely pairs. Simhash packs a page into 64 bits whose agreement tracks the angle between word vectors.

Duplicates are one way the web wastes a crawl. Change is another: a page fetched last month may be different today. With a fixed budget of fetches, how often should each page be revisited? [[crawl-freshness|Freshness and recrawling]] takes up that question.

## References

- Broder, A. Z. (1997). On the resemblance and containment of documents. In *Proceedings of Compression and Complexity of Sequences 1997*, 21–29. IEEE.
- Broder, A. Z., Glassman, S. C., Manasse, M. S., and Zweig, G. (1997). Syntactic clustering of the web. *Computer Networks and ISDN Systems*, 29(8–13), 1157–1166.
- Charikar, M. S. (2002). Similarity estimation techniques from rounding algorithms. In *Proceedings of STOC 2002*, 380–388.
- Manku, G. S., Jain, A., and Das Sarma, A. (2007). Detecting near-duplicates for web crawling. In *Proceedings of WWW 2007*, 141–150.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 19.6. Cambridge University Press.
