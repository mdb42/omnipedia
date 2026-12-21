---
title: Near-Duplicate Detection
summary: Finding pages whose content largely repeats other pages, worked by hand on two sentences that differ in two words. Exact fingerprints and what they miss; shingling and the Jaccard coefficient; MinHash with its proof and standard error; banding and its S-curve with thresholds; grouping pairs by union-find and super-shingles; simhash with the random-hyperplane argument and the block search for fingerprints a few bits apart; Henzinger's comparison of shingles and simhash on 1.6 billion pages; and a 21 December 2026 crawl of this site's 900 pages, with and without its navigation. Five worked problems.
tags: information retrieval, web crawling, duplicate detection, hashing
parent: web-crawling
---

Documents are near-duplicates when the Jaccard coefficient $J$ of their $k$-word shingle sets is high; the page's two example sentences, differing in the 4th and 11th of their twelve words, score $1/3$ at $k = 3$. MinHash estimates $J$ from $m$ minimum hash values, each agreeing with probability exactly $J$ under a uniformly random ordering of the shingles (proved here), giving standard error $\sqrt{J(1-J)/m}$. Banding 200 values as 20 bands of 10 compares a pair with probability 0.9998 at $J = 0.9$ and 0.019 at $J = 0.5$. Simhash bits agree with probability $1 - \theta/\pi$ for Gaussian directions, approximately for ±1 votes. On 1.6 billion web pages both methods were precise across sites, imprecise within one (Henzinger, 2006). Limits: one judge labeled her sampled pairs and recall was unmeasured; this site's crawl sampled 2,000 of 404,550 pairs.

Two sentences differ in two words. The first, $d_1$, reads *the crawler fetches each page and follows its links to new pages*, and the second, $d_2$, reads *the crawler fetches every page and follows its links to other pages*. A reader sees at once that they are near-duplicates, nearly the same text. A crawler's exact test, which compares hashes of the whole content, sees two unrelated documents. Measuring "nearly the same" takes a number that moves a little when the text moves a little, and doing it for billions of pages takes a way to find the similar pairs without comparing every pair.

**Near-duplicate detection** is the task of finding documents whose content largely repeats that of other documents. The web repeats itself: the same story runs on many sites, documentation is mirrored on many servers, and one page is reachable under several URLs. Manning, Raghavan and Schütze (2008, §19.6) report that "by some estimates, as many as 40% of the pages on the Web are duplicates of other pages", many of them legitimate copies, such as repositories mirrored for redundancy. Henzinger (2006, §3) notes that such percentages depend on the crawler, especially on how it handles session ids, which often produce exact duplicates. Copies cost at every stage. They take index space and slow or raise the cost of serving results (Henzinger, 2006, §1), and a crawler that recognizes a newly fetched page as a near-duplicate can skip it and its outgoing links, saving bandwidth, storage and load on the remote host (Manku, Jain and Das Sarma, 2007, §1).

This page assumes the content-seen test of [[crawler-architecture|Crawler Architecture]], document vectors and their angle as [[cosine-similarity|Cosine Similarity]] defines them, and [[binomial-distribution|The Binomial Distribution]]. [[spelling-correction|Spelling Correction and Phonetic Matching]] uses the same Jaccard coefficient on letter bigrams. This page is the home of shingling, MinHash and its proof, banding and its S-curve, simhash with the random-hyperplane argument, and the block search for fingerprints a few bits apart; [[locality-sensitive-hashing|Locality-Sensitive Hashing]] builds on all of them. It follows Manning, Raghavan and Schütze (2008, §19.6), Leskovec, Rajaraman and Ullman (2020, chapter 3), Broder (1997), Broder, Glassman, Manasse and Zweig (1997), Manku, Jain and Das Sarma (2007) and Henzinger (2006). The worked numbers are computed by `tools/experiments/crawling/nearduplicate_math.py` in the site repository and the crawl of this site by `sitecrawl.py` in the same folder; values are rounded as printed.

## Exact fingerprints and the copies they miss

An exact copy can be found with a **fingerprint**: a short digest of the page's content, such as 64 bits of a hash. Two pages with different fingerprints certainly differ. When two fingerprints are equal, Manning, Raghavan and Schütze (2008, §19.6) test whether the pages themselves are equal before declaring one a copy of the other. The [[crawler-architecture|crawler]]'s content-seen test keeps the fingerprints of all fetched pages and checks each new page against them. Broder, Glassman, Manasse and Zweig (1997, §5.2) used the same step to set aside identical documents before their clustering, and describe widening it by fingerprinting a canonical form of each document, so that documents differing only in formatting count as identical too.

Exact fingerprints are brittle. A copy that differs only in a timestamp, an advertisement or a visitor counter gets an entirely different hash, although, as Manku, Jain and Das Sarma (2007, §1) put it, "these differences are irrelevant for web search". The two crawler sentences, which share ten of their twelve words, have unrelated fingerprints, so an exact test calls them different documents.

The scale of what exact matching misses was measured early. Broder, Glassman, Manasse and Zweig (1997, §7) clustered 30 million documents from an AltaVista walk of the web made in April 1996, putting together documents that resembled each other by at least 50 percent. They found 3.6 million clusters holding 12.3 million documents. Of these, 2.1 million clusters held only identical documents, 5.3 million in all, and the other 1.5 million clusters held 7 million documents that mixed exact copies with similar ones. An exact fingerprint finds the first kind of cluster and splits the second. What is needed is a measure that changes a little when the text changes a little.

## Shingling and the Jaccard coefficient

**Shingling** compares documents by the short word sequences they share: two documents that share most of their short phrases share most of their text. Henzinger (2006, §1) traces methods that avoid comparing every pair of documents to earlier work on sequences of characters; Broder, Glassman, Manasse and Zweig (1997) used sequences of words to find near-duplicate web pages. The **$k$-shingles** of a document are its sequences of $k$ consecutive words. Broder and colleagues first reduce each document to a canonical sequence of tokens that ignores formatting, HTML commands and capitalization (1997, §2), and they keep the shingles as a set, so a repeated shingle counts once. Manning, Raghavan and Schütze (2008, §19.6) illustrate with $k = 4$: the document *a rose is a rose is a rose* has three distinct 4-shingles, *a rose is a*, *rose is a rose* and *is a rose is*. Two documents are compared by the **Jaccard coefficient** of their shingle sets, which Broder and colleagues call their **resemblance**:

$$J(S_1, S_2) = \frac{\lvert S_1 \cap S_2 \rvert}{\lvert S_1 \cup S_2 \rvert}.$$

Here $S_1$ and $S_2$ are the two shingle sets, and the coefficient is the number of shingles they share divided by the number in either. Identical documents score 1 and documents with no shingle in common score 0. Manning, Raghavan and Schütze (2008, §19.6) declare two pages near-duplicates above a threshold such as 0.9; Broder and colleagues clustered at 0.5 (1997, §7). Resemblance is not transitive, as Broder and colleagues point out (1997, §2): consecutive versions of a paper may be "roughly the same" while version 100 is far from version 1.

### The two crawler sentences shingled

**Example (ten shared words, a resemblance of one third).** The two crawler sentences share 10 of their 12 words, yet the Jaccard coefficient of their sets of 3-shingles is exactly 1/3. Each sentence has twelve words and so ten 3-shingles. Together they have 15 distinct shingles, listed here in alphabetical order and numbered for the hand calculations below:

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

Five shingles are shared and the union has 15, so $J(d_1, d_2) = 5/15 = 1/3$.

The value is low because each changed word destroys every shingle that contains it, which is up to $k$ shingles. With $k = 3$, the two changed words remove five of each sentence's ten shingles. Two documents that each share half of their shingles with the other always score 1/3, since the union holds the shared half once and both unshared halves; Leskovec, Rajaraman and Ullman (2020, §3.8.6) give the same arithmetic for two news pages that share their story but not the material around it. On a sentence this short the effect is drastic. On a page of 2,000 words the same two edits would remove at most 6 of about 2,000 shingles, and the coefficient would stay near 1. Shingling counts how much text two documents share in the same order, and short documents are fragile under it.

### Shingle length

The length of a shingle sets how strict the test is. A second pair shows the effect. Take $d_3$ = *a rose is a rose is a rose*, the example sentence of Manning, Raghavan and Schütze, and $d_4$ = *a rose is a flower which is a rose*, with $k = 3$. The document $d_3$ has 3 distinct shingles and $d_4$ has 7. They share 3 (*a rose is*, *rose is a*, *is a rose*), and their union has 7, so $J = 3/7 \approx 0.43$. With $k = 2$ the coefficient is $3/6 = 0.5$.

Shorter shingles make documents look more alike, because short word sequences are common to many texts. Leskovec, Rajaraman and Ullman (2020, §3.2.2) state the rule for choosing the length: $k$ should be large enough that any given shingle is unlikely to appear in any given document. Values in use for web pages vary. Manning, Raghavan and Schütze (2008, §19.6) call $k = 4$ typical, Broder, Glassman, Manasse and Zweig (1997, §3) used 10 words, Henzinger (2006, §2) chose 8 as lying between that 10 and the 5 of a later study, and Croft, Metzler and Strohman (2010, §3.7) give 5 to 10 words for large-scale web applications. Problem 1 below recomputes the crawler sentences with $k$ from 1 to 4.

## MinHash: estimating resemblance from a sketch

The Jaccard coefficient is the right measure, but computing it exactly means comparing the full shingle sets of every pair of pages. For 30 million documents Broder, Glassman, Manasse and Zweig (1997, §4) counted about $10^{15}$ comparisons, which they called "clearly infeasible". Broder (1997, §3) showed how to estimate the coefficient from a small, fixed-size **sketch** of each document. The idea in one sentence: shuffle all the shingles at random, and the chance that both documents have the same shingle first is exactly their Jaccard coefficient. A hash function does the shuffling.

### The MinHash theorem and its proof

**The formal version.** Let $h$ be a random reordering of all possible shingles: a function that gives every shingle a distinct value, with each of the possible orderings equally likely. Apply $h$ to every shingle of both documents and take the minimum value of each set. The probability that the two minimums are equal is exactly the Jaccard coefficient:

$$P\left[\min_{s \in S_1} h(s) = \min_{s \in S_2} h(s)\right] = J(S_1, S_2).$$

Manning, Raghavan and Schütze (2008, §19.6) state this as Theorem 19.1. Its core step is in Broder (1997, §3): the smallest element of the union under a random permutation lies in the intersection with probability equal to the resemblance. The proof takes three steps.

1. **Every shingle of the union is equally likely to come first.** Let $U = S_1 \cup S_2$, with $n$ shingles, and let $s^*$ be the shingle of $U$ with the smallest value. Take any two shingles $u$ and $v$ of $U$. Exchanging the values of $u$ and $v$ turns each ordering in which $u$ is first in $U$ into exactly one ordering in which $v$ is first in $U$, and back again. The two events therefore contain the same number of orderings, and all orderings are equally likely, so $P[s^* = u] = P[s^* = v]$. The $n$ probabilities are equal and sum to 1, so each is $1/n$. Shingles outside $U$ play no part.
2. **If $s^*$ is in both sets, the minimums are equal.** Each set is contained in $U$, so no shingle of either set has a smaller value than $s^*$. Since $s^*$ belongs to both, it is the minimum of each.
3. **If $s^*$ is in only one set, the minimums differ.** Say $s^*$ is in $S_1$ and not in $S_2$. Then the minimum of $S_1$ is $h(s^*)$. The minimum of $S_2$ is the value of some other shingle, and values are distinct, so it is not $h(s^*)$. If instead $s^*$ is in $S_2$ and not in $S_1$, the minimum of $S_2$ is $h(s^*)$ and the minimum of $S_1$ is the value of some other shingle, so again the two differ.

So the minimums agree exactly when $s^*$ falls in the intersection. By step 1 that has probability

$$\frac{\lvert S_1 \cap S_2 \rvert}{n} = \frac{\lvert S_1 \cap S_2 \rvert}{\lvert S_1 \cup S_2 \rvert} = J(S_1, S_2).$$

For the crawler sentences, $s^*$ is one of 15 shingles, and the minimums agree when it is one of the 5 shared ones. The script confirms the counting on a case small enough to enumerate: for the sets $\{0, 1, 2\}$ and $\{1, 2, 3, 4\}$, the minimums agree in 48 of the $5! = 120$ orderings of five elements, and $48/120 = 2/5$ is their Jaccard coefficient.

Two forms of sketch rest on this step. Broder (1997, §3) keeps, under one random permutation, the $s$ smallest values of each document, and estimates resemblance from how many of the smallest values of the union both documents hold. Manning, Raghavan and Schütze (2008, §19.6) instead use 200 independent permutations and keep the minimum under each, and Henzinger (2006, §2) uses 84 independent functions in the same way. The rest of this page follows the second form, which makes each position of the sketch an independent trial.

The theorem is about a uniformly random ordering in which every shingle has a distinct value, and step 3 uses that distinctness. A practical hash function only approximates such an ordering, in two ways. Its values are not ordered exactly at random, so the agreement probability is only close to $J$. And two different shingles can receive the same value, which makes the minimums agree although the shingles differ, and so pushes the estimate up. Broder (1997, §4.1) names the trade-off: short values save storage, and many collisions degrade the estimate. With 64-bit values collisions are rare: among $n$ shingles the expected number of colliding pairs is about $n^2/2^{65}$, which for the $10^4$ shingles of two long pages is about $2.7 \times 10^{-12}$, negligible next to the sampling error. Manning, Raghavan and Schütze (2008, §19.6) first hash each shingle to 64 bits and apply the random permutation to those values, so strictly their theorem concerns the sets of hashed values.

### MinHash by hand

To see the procedure on real numbers, number the 15 shingles of the crawler sentences as in their table. Use hash functions of the form $h(x) = (a x + b) \bmod 17$, where $x$ is the shingle's number and $a$ and $b$ are constants. Because 17 is prime and $a$ is not a multiple of it, each such function sends the 15 numbers to 15 different values, so it acts as a reordering of the shingles. Six functions give:

| $a$ | $b$ | Min over $d_1$ (shingle) | Min over $d_2$ (shingle) | Agree? |
|---|---|---|---|---|
| 1 | 0 | 0 (0) | 0 (0) | yes |
| 3 | 5 | 3 (5) | 0 (4) | no |
| 5 | 2 | 0 (3) | 1 (10) | no |
| 7 | 11 | 0 (13) | 2 (6) | no |
| 11 | 3 | 0 (9) | 1 (6) | no |
| 13 | 8 | 4 (1) | 0 (2) | no |

For the second row, $h(4) = (3 \cdot 4 + 5) \bmod 17 = 0$, so shingle 4, *every page and*, has the smallest value in the union. It belongs only to $d_2$, so $d_2$'s minimum is 0, while $d_1$'s smallest value is 3, from shingle 5. The first row is the identity ordering: shingle 0 is shared, so both minimums are 0.

The six functions agree once, an estimate of $1/6 \approx 0.17$ for a true value of $1/3$. That is not a flaw in the argument. Each function gives one yes-or-no answer, and six such answers cannot pin down a probability. Over the whole family, all $16 \times 17 = 272$ choices of $a$ from 1 to 16 and $b$ from 0 to 16, the minimums agree 91 times, a fraction of $0.335$. That is close to $1/3$ and not equal to it. The theorem promises exactly $1/3$ only for the set of all orderings, and this family is a small part of that set.

### How many hash functions

With $m$ independent hash functions, the sketch of a document is its list of $m$ minimum values, and the estimate of $J$ is the fraction of positions where two sketches agree. Each position agrees with probability $J$, independently of the others, so the number of agreements has a [[binomial-distribution|binomial distribution]] with $m$ trials and success probability $J$. Its mean is $mJ$ and its variance is $mJ(1-J)$. Dividing by $m$, the estimate has mean $J$, so it is unbiased, and standard error

$$\sqrt{\frac{J(1-J)}{m}}.$$

**Example (fifty values or a hundred).** For the crawler sentences, a sketch of 50 values is not enough to estimate $J = 1/3$ with a standard error below 0.05, and a sketch of 100 is, narrowly. With 50 the standard error is $\sqrt{(1/3)(2/3)/50} = 0.067$, and with 100 it is 0.047. For comparison, $m = 10$ gives 0.149 and $m = 200$ gives 0.033 (all rounded to three places). Because the error shrinks with $\sqrt{m}$, halving it takes four times as many hash functions. The figure shows 30 independent runs of the estimate, each with its own random hash functions, as $m$ grows.

{{figure: minhash-convergence.svg | MinHash estimates of the Jaccard coefficient of the two example sentences, 30 runs with different random hash functions. Notice that the middle half of the runs (shaded) narrows around the true value of 1/3 as the number of hash functions grows, and stays roughly within one standard error of it (dashed). With one hash function the estimate can only be 0 or 1.}}

At $m = 200$, the median estimate over the 30 runs was 0.333 and the middle half of the runs lay between 0.315 and 0.345. Manning, Raghavan and Schütze (2008, §19.6) use 200 permutations, "a choice suggested in the literature". Broder (1997, §4.2), approximating the count of common samples by a binomial distribution, judged that "100 samples seems reasonable and 200 seems more than enough", and noted that a fixed sample estimates worst when the resemblance is near 0.5. A page of thousands of words is reduced to 200 numbers, and comparing two pages costs 200 comparisons regardless of their length: the sketch size depends on the precision wanted, not on the length of the documents.

## Banding: comparing only the pairs likely to be similar

Sketches make each comparison cheap, but there are still too many comparisons. Comparing all pairs is quadratic: a billion pages make about $5 \times 10^{17}$ pairs. Large systems avoid it by grouping sketches that share values, so that only pages likely to be similar are compared at all. The same obstacle arises for vectors, where [[nearest-neighbor-search-in-high-dimensions|Nearest Neighbor Search in High Dimensions]] shows that a full scan is the exact baseline and that tree indexes examine nearly every vector in a hundred dimensions. Hashing groups of sketch positions together is a form of **locality-sensitive hashing**; Charikar (2002, §1) describes MinHash as an instance of the locality-sensitive hashing scheme that Indyk and Motwani (1998) introduced.

One common scheme, the **banding technique**, cuts the sketch of $m$ values into $b$ **bands** of $r$ values each, with $m = br$. Each band is hashed as a whole, and pages whose bands hash to the same value are put in the same bucket. Two pages become a **candidate pair** if they match in every value of at least one band, and only candidate pairs are compared. Leskovec, Rajaraman and Ullman (2020, §3.4.1 and §3.4.2) set out the scheme and its analysis. [[locality-sensitive-hashing|Locality-Sensitive Hashing]] states the general definition, proves Indyk and Motwani's bound on the query time of such an index, and measures the index on word vectors with the random hyperplanes of the simhash section below.

The idea of the analysis: a band is strict, since all of its values must agree, and the set of bands is lenient, since any one of them will do. Strictness suppresses dissimilar pairs, and leniency rescues similar ones.

**The formal version.** Let $s$ be the Jaccard coefficient of a pair of pages. By the MinHash theorem, their sketches agree in any one position with probability $s$, and the $m$ positions use independent hash functions, so the positions agree or disagree independently of each other.

1. A given band matches when all $r$ of its positions agree. By independence that has probability $s \cdot s \cdots s = s^r$.
2. The band therefore fails to match with probability $1 - s^r$.
3. Different bands use different positions, so they fail independently, and all $b$ bands fail with probability $(1 - s^r)^b$.
4. The pair is a candidate when not all bands fail, which has probability

$$f(s) = 1 - (1 - s^r)^b.$$

The script confirms the formula by enumeration for $b = 2$ bands of $r = 2$: adding up the probabilities of the agreement patterns in which the first two or the last two positions all agree gives $1 - (1 - s^2)^2$.

With a 200-value sketch in 20 bands of 10, a pair with $J = 0.9$ is compared with probability $1 - (1 - 0.9^{10})^{20} = 0.9998$ and a pair with $J = 0.5$ with probability 0.019. The crawler sentences, at $J = 1/3$, are compared with probability 0.0003, so such a pair would almost never be examined.

**Where the curve rises.** The function $f$ increases from 0 at $s = 0$ to 1 at $s = 1$, and its graph is S-shaped: flat, then steep, then flat. Three numbers locate the steep part, and they lie close together.

- **The approximation $(1/b)^{1/r}$.** For any $x$ between 0 and 1, $(1 - x)^b \ge 1 - bx$ (Bernoulli's inequality), so $f(s) \le b\,s^r$. A pair is a candidate with probability at most $b\,s^r$, which is small as long as $s^r$ is well below $1/b$, that is, as long as $s$ is well below $(1/b)^{1/r}$. At $s = (1/b)^{1/r}$ itself, $s^r = 1/b$ and $f = 1 - (1 - 1/b)^b$, which is $0.642$ for $b = 20$ and approaches $1 - 1/e = 0.632$ as $b$ grows. So $(1/b)^{1/r}$ is the similarity at which a pair has a little under a two-in-three chance of being compared. Leskovec, Rajaraman and Ullman (2020, §3.4.2) define the threshold as the similarity at which the probability is 1/2, say that it lies roughly where the rise is steepest, and give $(1/b)^{1/r}$ as an approximation to it.
- **The halfway point.** Solving $f(s) = 1/2$ gives $(1 - s^r)^b = 1/2$, so $s^r = 1 - 2^{-1/b}$ and $s = (1 - 2^{-1/b})^{1/r}$.
- **The steepest point.** The slope is $f'(s) = b\,r\,s^{r-1}(1 - s^r)^{b-1}$. Setting the derivative of $\ln f'(s) = \ln(br) + (r-1)\ln s + (b-1)\ln(1 - s^r)$ to zero gives $(r-1)/s = (b-1)\,r\,s^{r-1}/(1 - s^r)$, that is $(r-1)(1 - s^r) = (b-1)\,r\,s^r$, so $s^r = (r-1)/(br-1)$.

The table gives the three points for a 200-value sketch cut three ways.

| Bands $b$ × values $r$ | $(1/b)^{1/r}$ | Halfway point | Steepest point |
|---|---|---|---|
| 40 × 5 | 0.478 | 0.444 | 0.458 |
| 20 × 10 | 0.741 | 0.713 | 0.734 |
| 10 × 20 | 0.891 | 0.874 | 0.889 |

For each cut the three points lie close together, and the choice of $b$ and $r$ moves them together.

**Example (twenty bands of ten or forty of five).** A system that must catch pairs sharing about half their shingles, $J = 0.5$, with the same 200 values should use 40 bands of 5, not 20 bands of 10. Shorter bands are easier to match in full, and there are more chances to match one. Such a pair is compared with probability 0.72 under 40 bands of 5, against 0.019 under 20 bands of 10. The price is more candidate pairs at low similarity: even the crawler sentences, at $J = 1/3$, are compared with probability 0.15.

{{figure: banding-s-curves.svg | Probability that a pair of pages is compared, as a function of its Jaccard coefficient, for a 200-value sketch cut into bands in three ways. Notice how steeply each curve rises around its threshold: about 0.48 for 40 bands of 5, 0.74 for 20 bands of 10, and 0.89 for 10 bands of 20. Pairs well below the threshold are almost never compared.}}

Leskovec, Rajaraman and Ullman (2020, §3.4.3) turn the analysis into advice: choose $b$ and $r$ so that $(1/b)^{1/r}$ is near the similarity wanted, lower if missing similar pairs is the costlier error, higher if speed and fewer false candidates matter more. Problem 4 below works one such choice.

### From candidate pairs to groups of copies

Candidate pairs still have to be confirmed and turned into groups of pages, of which one member is kept. Broder, Glassman, Manasse and Zweig (1997, §4.1) did both by sorting. They listed every sketch value with the document that holds it, sorted the list by value, generated each pair of documents that share a value, and summed the shared values of each pair. Pairs above the resemblance threshold were then linked in a union-find structure: each document starts in a set of its own, every confirmed pair merges the sets of its two documents, and the connected components are the clusters. Manning, Raghavan and Schütze (2008, §19.6) describe the same steps, with the threshold as a count (at 80 percent, at least 160 shared values of 200), and call the grouping "essentially a variant" of single-link clustering. Because resemblance is not transitive, a chain of pairs that each pass the threshold can put two pages that do not resemble each other in one cluster; this is the chaining of single linkage that [[hierarchical-clustering|Hierarchical Clustering]] describes.

The sorting step is expensive: the pairs generated for one sketch value grow with the square of the number of documents that share it. Broder and colleagues found that the very common shingles, shared by more than 1,000 documents, were nearly all mechanically generated, such as HTML comments naming the program that wrote a page and headers or footers shared by automatically generated pages, and they ignored them (1997, §5.1). To avoid the pair counting altogether they proposed **super-shingles** (1997, §5.3): sort the values of a document's sketch and shingle that sorted sequence in turn, so that two documents sharing even one super-shingle share a run of sketch values. Documents that share a super-shingle are put together directly, with no pair counts. The authors state its two costs. It works poorly for short documents, which have few super-shingles and so a lower chance of sharing one, and it cannot detect containment, because the extra shingles of the larger document interleave with the common ones and change every run. Manning, Raghavan and Schütze (2008, §19.6) present the same device as a heuristic that "can be highly effective" in reducing the pairs examined.

A related device appears in the version of the shingle method that Henzinger (2006, §2) evaluated: 84 minimum values are cut into 6 groups of 14, each group is fingerprinted as one supershingle, and two pages count as near-duplicates when at least two of their 6 supershingles agree. Read in the terms of this page, that is banding with 6 bands of 14 values and a requirement of two matching bands instead of one.

## Simhash: one short fingerprint per page

A MinHash sketch holds 200 values per page. One short fingerprint can do a similar job, with a different measure of similarity. **Simhash**, as Manku, Jain and Das Sarma (2007, §2) call it after Charikar (2002), maps a document's weighted features to a single short bit string, so that documents whose feature vectors point in nearly the same direction, in the sense of [[cosine-similarity|cosine similarity]], get strings that differ in few bits. Manku and colleagues describe the computation for web pages (2007, §2):

1. Extract the page's features, each with a weight. Manku and colleagues compute them with tokenization, case folding, stop-word removal, stemming and phrase detection; the simplest case is words weighted by their counts.
2. Hash each feature to an $f$-bit value, with $f = 64$ for example.
3. Keep $f$ running totals, all starting at zero. For each feature and each bit position $i$, add the feature's weight to total $i$ if bit $i$ of the feature's hash is 1, and subtract it if the bit is 0.
4. Bit $i$ of the simhash is 1 if total $i$ is positive, and 0 otherwise.

Each feature votes on every bit, with a strength equal to its weight. Two documents that share most of their features share most of the votes, so most of their totals have the same sign. Manku and colleagues name the size as simhash's advantage: Broder's shingle-based fingerprints take 24 bytes per page (the version Henzinger evaluated, below, stores six 64-bit supershingles, 48 bytes), and for 8 billion pages they found 64 bits enough (2007, §2).

### Simhash by hand

Take the words of the first crawler sentence, $d_1$ (*the crawler fetches each page and follows its links to new pages*), as features, each with weight 1, and hash each of its 12 words to 64 bits by taking the first 64 bits of its MD5 hash. The first 8 bits of each word's hash, and the resulting totals, are:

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

The simhash fingerprints of the two crawler sentences differ in 7 of their 64 bits. That is few: documents with no words in common are expected to differ in about 32. The reason is geometric. Charikar (2002, §3) states the probability for one bit computed from a random direction whose coordinates are Gaussian, and notes that Goemans and Williamson used it in their rounding scheme for the maximum cut problem; Leskovec, Rajaraman and Ullman (2020, §3.7.2) give the geometric argument.

The picture is a random plane through the origin. Two document vectors make an angle $\theta$. A random plane passes between them with probability $\theta / \pi$, and only then do they fall on opposite sides of it. If a bit is computed as the sign of the projection of a document's feature vector onto a random direction, the bit therefore agrees with probability

$$P[\text{bit agrees}] = 1 - \frac{\theta}{\pi}.$$

**The argument in full.** Let $u$ and $v$ be the two document vectors, at an angle $\theta$ between 0 and $\pi$, and let $w$ be a random direction whose coordinates are independent standard normal variables. The bit of $u$ is 1 when $w \cdot u > 0$, and likewise for $v$.

1. Only the part of $w$ that lies in the plane spanned by $u$ and $v$ matters, because the part perpendicular to that plane contributes nothing to $w \cdot u$ or $w \cdot v$.
2. The distribution of $w$ is the same in every direction: its density depends only on the length of $w$, so rotating the space does not change it. The same is true of its part in the plane. The direction $\varphi$ of that part is therefore uniform over the full circle of $2\pi$.
3. Measure angles in the plane from $u$, so that $u$ is at angle 0 and $v$ at angle $\theta$. Then $w \cdot u > 0$ exactly when $\varphi$ is within a quarter turn of $u$, that is, between $-\pi/2$ and $\pi/2$. And $w \cdot v > 0$ exactly when $\varphi$ is between $\theta - \pi/2$ and $\theta + \pi/2$.
4. The two bits differ when $\varphi$ lies in one of these half circles and not the other. That happens on two arcs, from $-\pi/2$ to $\theta - \pi/2$ and from $\pi/2$ to $\theta + \pi/2$, each of length $\theta$.

The bits differ with probability $2\theta / 2\pi = \theta/\pi$ and agree with probability $1 - \theta/\pi$.

Hashing each feature to $\pm 1$ in every bit position, as step 3 of the simhash computation does, is projection onto a random direction whose coordinates are $\pm 1$ instead of normally distributed. The distribution of such a direction is not unchanged by rotations, so step 2 of the argument fails and the formula holds only approximately. Leskovec, Rajaraman and Ullman (2020, §3.7.3) call $\pm 1$ directions "sufficiently random", and their own four-dimensional example shows the gap: over all 16 such directions, two vectors at about 38 degrees are estimated at 45. For the crawler sentences the exact value can be computed. The two sentences use 14 distinct words, so there are $2^{14} = 16{,}384$ ways to assign $\pm 1$ to them. Counting a zero total as bit 0, as step 4 does, the bits of $d_1$ and $d_2$ agree in 13,612 of them, a probability of $0.831$. The formula gives $0.814$ for the same pair, as computed next.

**Check on the crawler sentences.** The word-count vectors of $d_1$ and $d_2$ share 10 of their 12 words, each with count 1. Their cosine similarity is $10/12 = 0.833$, and the angle between them is 33.6 degrees. The formula predicts that $1 - 33.6/180 = 0.814$ of the bits agree. The observed fraction, $57/64 = 0.891$, is within the variation expected from 64 random bits, whose standard deviation here is about 0.049. It is 1.6 standard deviations above the formula's value, and 1.3 above the exact value of $0.831$ for $\pm 1$ votes, whose standard deviation is 0.047.

**Example (documents with no words in common).** The sentence $d_3$ (*a rose is a rose is a rose*) shares no words with $d_1$, and about half of the 64 bits of their fingerprints, 32, should agree. With no words in common, the vectors are at 90 degrees, and $1 - 90/180 = 0.5$. A reader might expect unrelated documents to agree in almost no bits, but disagreement in every bit would mean opposite vectors, not unrelated ones. The actual fingerprints differ in 37 bits, so 27 of 64 agree, 0.42.

### The 3-bit threshold

Manku, Jain and Das Sarma (2007, §4.1) used 64-bit simhash fingerprints on a repository they give as "8B" web pages, and treated two pages as near-duplicates if their fingerprints differed in at most 3 bit positions. They chose the 3 by measurement. For each distance from 1 to 10 bits they sampled pairs of fingerprints at exactly that distance and tagged each pair by hand as a true near-duplicate (pages differing only in counters, advertisements or timestamps), a false one, or unknown. At 3 bits, by their account, precision and recall on the sample were both "near 0.75". They add that in practice the result may serve as one of several scores that set a URL's crawl priority rather than as a yes-or-no decision (2007, §1, note 1).

By the random-hyperplane formula, under which a bit agrees with probability $1-\theta/\pi$, 3 of 64 bits are expected to differ when the angle is $3/64 \times 180 \approx 8.4$ degrees, a cosine similarity near 0.99. The threshold is aimed at pages that are very similar indeed. It is not a sharp cut at that angle: with only 64 bits, pages somewhat further apart sometimes fall within 3 bits, and pages somewhat closer sometimes do not. A single 64-bit fingerprint per page is far more compact than a sketch of 200 values, at the cost of a coarser measure of similarity.

### Finding fingerprints that differ in a few bits

Banding answered the all-pairs problem for sketches. Simhash needs its own answer: given a fingerprint, find every stored fingerprint that differs from it in at most $k$ bits, without scanning all of them. Manku, Jain and Das Sarma (2007, §3) build it on a counting argument.

Cut the 64 bits into $k + 1$ blocks. If two fingerprints differ in at most $k$ bits, the differing bits fall in at most $k$ of the blocks, so at least one block is identical in both. For $k = 3$, cut the fingerprint into four blocks of 16 bits. Any fingerprint within 3 bits of the query agrees with it exactly on at least one of the four blocks.

That turns a search for near matches into four searches for exact matches. Keep four copies of the table of fingerprints. In copy $i$, block $i$ is moved to the front and the copy is sorted. For a query, look up in each copy the stored fingerprints whose leading block equals the query's, which a sorted table finds by binary search, and compare each of those with the query in full. Nothing within 3 bits is missed, by the counting argument. Among 8 billion random fingerprints about $8 \times 10^9 / 2^{16} \approx 122{,}000$ share a given 16-bit block, so each of the four probes examines that many instead of 8 billion. The paper writes $8\text{B} = 2^{34}$, although $2^{34}$ is about 17 billion, and so quotes at most $2^{34-16} = 2^{18}$, about 262,000, fingerprints per probe for this four-table design (2007, §3.1.1). Its other designs keep more tables in order to match on more leading bits: with 20 tables, each matching 31 to 33 leading bits, a probe retrieves at most $2^{34-31} = 8$ fingerprints on average. More tables cost space and save checks. The script runs the four-table method against a brute-force search on 3,300 fingerprints: the four lookups examine 212 candidates and find the same 136 fingerprints within 3 bits of the query.

Henzinger (2006, §3.3) used the same counting argument at a larger scale: she cut 384-bit fingerprints into 12 pieces of 4 bytes, which finds every pair differing in up to 11 bits.

**Example (blocks of the two fingerprints).** The fingerprints of $d_1$ and $d_2$ differ in 7 bits, so cut into 8 blocks of 8 bits they must agree on at least one block, and they agree on two. Written in bytes they are `93 26 4c 67 44 04 01 9d` and `91 06 0e 27 44 84 03 9d`, and the fifth and eighth bytes are equal. Cut into four blocks of 16 bits they agree on none, which is consistent with the argument: it promises a shared block only for fingerprints at most 3 bits apart.

## Shingles against simhash on 1.6 billion pages

Shingles and simhash measure different things. The Jaccard coefficient of shingle sets depends on word order and on every edit, as the crawler sentences showed: two scattered edits cut it to 1/3, while their simhash fingerprints still agree in 57 of 64 bits. Simhash over words ignores order, so a page whose paragraphs have been rearranged keeps nearly the same simhash, while its shingle set changes at every boundary between moved paragraphs. Which difference matters on the web was measured by Henzinger (2006).

Henzinger compared the two methods on 1.6 billion distinct pages from a crawl by Google's crawler. A preprocessing step kept one page of each group with identical token sequences; by her estimate it removed 25 to 30 percent of the pages (2006, §3). Her version of the shingle method used 8-token shingles, 84 minimum values and 6 supershingles, and called two pages near-duplicates when at least two supershingles agreed. Her version of Charikar's random-projection method, the simhash of this page, used 384 bits from $\pm 1$ projections, so both methods stored 48 bytes per page, and called two pages near-duplicates when at least 372 bits agreed, a threshold chosen so that both methods returned about the same number of correct pairs (§2 and §3.3). A human judge labeled sampled pairs as correct, incorrect or undecided; a pair was correct when the pages differed only in items such as a session id, a timestamp, a visitor count or the URL, when the difference was invisible to visitors, or when both were entry pages to the same site. Recall could not be measured at that scale (§3, §3.1).

The results divide by site. On pairs from different sites both methods were precise, 0.86 for shingles and 0.90 for simhash; on pairs from the same site both were poor, 0.34 and 0.36 (§3.2, §3.3). Overall precision was 0.38 for shingles and 0.50 for simhash, mainly because 92 percent of the shingle method's pairs were on the same site against 74 percent of simhash's. Henzinger gives the cause for the shingle method: pages on one site "very often" share boilerplate text and differ only in the main item in the center of the page, and with enough boilerplate the method cannot tell the item from the template (§3.2). Her definition of an incorrect pair names the case: two shopping pages with common boilerplate but a different product in the center (§3.1). In her conclusions she attributes the poor same-site precision of both methods mostly to boilerplate (§4).

The failures of each method also follow from what it counts. Two databases whose pages differ in about 10 to 30 consecutive tokens inside long common text were a main source of the shingle method's errors; simhash returned only three of those pairs in the sample. The largest source of simhash's errors was a business directory whose pages differ in about 1 to 5 tokens, not necessarily consecutive, among about 1,000 common ones. The shingle method returned none of those pairs in her sample, and Henzinger explains why: separated differences each destroy several shingles (§3.2, §3.3). The crawler sentences are a small case of the second kind: scattered differences that cut the shingle coefficient and leave the simhash nearly unchanged. A combined method, shingle pairs kept only when their simhash agreement reached 355 of 384 bits, reached precision 0.79 on a held-out sample while keeping 79 percent of the shingle method's correct pairs (§3.5).

## Duplicates on this site

The crawler sentences were built to be similar. The pages of this site were not, and they show what the measures report on real pages. On 21 December 2026 `sitecrawl.py` crawled a local copy of the site at commit a436370c, when it had 895 library pages, and fetched 900 pages in all. No two of the 900 had the same fingerprint of their full text. For 2,000 pairs sampled once at random (seed 0), out of $900 \times 899 / 2 = 404{,}550$ possible, the 4-shingle Jaccard coefficient of the lowercased text was:

| Text compared | Mean | Maximum |
|---|---|---|
| Whole page, including the site's navigation and footer | 0.005 | 0.041 |
| The page's main element only | 0.002 | 0.030 |

The main element leaves out the site's navigation bar and footer but keeps each page's breadcrumbs, title, tags, summary and contents list, and, where the page has them, the list of pages that link to it and its review line. No sampled pair came near any threshold in use. The sample covers about one pair in 200, so it cannot rule out a near-duplicate pair elsewhere on the site, while the exact-fingerprint check covered all 900 fetched pages (the crawl skipped the URLs that robots.txt disallows).

The most similar sampled pair, by main text, was [[describing-data|Descriptive Statistics]] and [[hypothesis-testing|Hypothesis Testing]], two pages that each list the articles of one part of the Statistics collection. Their coefficient was 0.030, and a 200-value MinHash sketch estimated it as 0.035 (7 of 200 positions agreeing), within one standard error, about 0.012. Read side by side, their source files share mostly the reference entries they both list and one sentence on where their numbers are computed; that reading is the site's and was not measured on the crawled text.

The navigation and footer raised the mean from 0.002 to 0.005 and the maximum from 0.030 to 0.041, a small effect because they are short next to the articles. Where pages share far more template text than these do, the effect is larger, and Henzinger attributes the same-site errors of both methods mostly to it (2006, §4). Two remedies appear in the sources. Broder, Glassman, Manasse and Zweig (1997, §5.1) ignored the very common shingles, which were mostly mechanically generated. Leskovec, Rajaraman and Ullman (2020, §3.8.6) describe shingles that each begin with a stop word, which prose contains in abundance and advertisements and headlines rarely do, so that the shingle set follows the article and not the page around it. Extracting the part that matters before fingerprinting is also the basis of the change detection in [[monitoring-websites|Monitoring Websites]].

## Terms used on this page

- **Fingerprint**: a short hash of a page's content; equal fingerprints mean, with high probability, equal content.
- **$k$-shingle**: a sequence of $k$ consecutive words (tokens) of a document; a document is represented by the set of its shingles.
- **Jaccard coefficient (resemblance)**: the size of the intersection of two sets divided by the size of their union.
- **MinHash sketch**: the list of minimum hash values of a document's shingles under $m$ independent hash functions; two sketches agree in a position with probability equal to the Jaccard coefficient.
- **Band, candidate pair**: a band is a group of $r$ consecutive sketch positions; two pages are a candidate pair when all positions of at least one band agree.
- **Locality-sensitive hashing**: hashing designed so that similar items collide more often than dissimilar ones.
- **Super-shingle**: a shingle of the sorted sketch values (Broder and colleagues) or a fingerprint of a group of minimum values (Henzinger's supershingle); a shared one marks a likely similar pair.
- **Simhash**: a fingerprint whose bits are the signs of weighted votes of a page's features, so that similar pages differ in few bits.
- **Hamming distance**: the number of bit positions in which two fingerprints differ.
- **Boilerplate**: text repeated across the pages of a site, such as navigation, headers and footers.

## Worked problems

Problem 2 is adapted from Manning, Raghavan and Schütze (2008), Exercise 19.8, with new numbers. The others are posed on the crawler sentences and on the formulas of this page. The numbers of Problems 1 to 5, including Problem 2's simulation (one run each, seed 0), are checked in `nearduplicate_math.py`.

**Problem 1 (other shingle lengths).** Compute the Jaccard coefficient of $d_1$ and $d_2$ for shingles of 1, 2 and 4 words.

The sentences have 12 words each and differ in the 4th word (*each*, *every*) and the 11th (*new*, *other*). A sentence of 12 words has $12 - k + 1$ shingles of $k$ words, and none repeats here. A shingle is shared exactly when it contains neither changed word.

- **$k = 1$.** The shingles are the words. Ten are shared, and the union has $12 + 12 - 10 = 14$, so $J = 10/14 = 0.714$.
- **$k = 2$.** Each sentence has 11 shingles. The 4th word lies in two of them (words 3 to 4 and 4 to 5) and the 11th in two (words 10 to 11 and 11 to 12). That leaves $11 - 4 = 7$ shared, a union of $11 + 11 - 7 = 15$, and $J = 7/15 = 0.467$.
- **$k = 4$.** Each sentence has 9 shingles. The 4th word lies in four of them (those starting at words 1, 2, 3 and 4). The 11th lies in only two (those starting at words 8 and 9), because no shingle starts after word 9. That leaves $9 - 6 = 3$ shared, a union of $9 + 9 - 3 = 15$, and $J = 3/15 = 0.2$.

With the value $1/3$ for $k = 3$, the coefficient falls from 0.714 to 0.467 to 0.333 to 0.2 as $k$ goes from 1 to 4. Longer shingles make the same two edits count for more.

**Problem 2 (adapted from Exercise 19.8).** Search engines $A$ and $B$ each crawl a random subset of the web, of the same size. Some pages are duplicates: exact copies at different URLs, and a duplicated page has exactly two copies. Duplicates are spread uniformly through the crawled pages. $A$ indexes every page it crawled. $B$ indexes only one copy of each duplicated page. If 40 percent of $A$'s indexed URLs are in $B$'s index, and 50 percent of $B$'s indexed URLs are in $A$'s index, what fraction of the web consists of pages without a duplicate?

Write $\lvert A \rvert$ and $\lvert B \rvert$ for the sizes of the two indexes. The URLs that are in both indexes can be counted from either side, and the two counts are the same set:

$$0.40\,\lvert A \rvert = 0.50\,\lvert B \rvert, \qquad \text{so} \qquad \lvert B \rvert = 0.8\,\lvert A \rvert.$$

Both engines crawled the same number of URLs, and $A$ indexed all of its crawl, so $B$'s index is 0.8 of its own crawl. $B$ discarded one fifth of its crawl, one URL for each duplicated page of which it held both copies.

The statement is loose at this point. It does not say whether a crawl that holds one copy of a duplicated page also holds the other, and the answer depends on it. Write $q$ for the fraction of the web's pages that have a duplicate.

**Reading 1: the two copies are crawled together.** If a crawl holds both copies of a duplicated page or neither, every duplicated pair in $B$'s crawl cost it one URL. The discarded fifth is one copy of each pair, so the pairs make up two fifths of the crawl. The crawl is a random sample of the web, so $q = 0.4$, and **60 percent of the web consists of pages without a duplicate**. This is the shortest solution.

**Reading 2: every URL is crawled independently.** Let each engine crawl a random fraction $p$ of the web's URLs, independently of each other and of which pages are duplicates. A URL in $B$'s index is in $A$'s crawl with probability $p$, and the problem says that fraction is 0.50, so $p = 0.5$. A URL in $A$'s crawl is in $B$'s crawl with probability $p$, and then it is in $B$'s index unless it is a duplicated page ($q$) whose other copy $B$ also crawled ($p$) and it is the copy $B$ dropped (one half). So

$$0.40 = p\left(1 - \frac{q\,p}{2}\right) = 0.5\left(1 - \frac{q}{4}\right), \qquad q = 0.8,$$

and **20 percent of the web consists of pages without a duplicate**. As a check, $B$ drops one URL for each of the $qN/2$ pairs that falls wholly in its crawl, which has probability $p^2$: that is $0.4N \times 0.25 = 0.1N$ URLs from a crawl of $0.5N$, the fifth found above.

A simulation of each reading in `nearduplicate_math.py` on a web of 400,000 pages (one run each, seed 0) reproduces the stated figures: 0.399 and 0.500 with copies crawled together and $q = 0.4$, and 0.401 and 0.502 with independent URLs and $q = 0.8$. Both readings fit the data, so the data alone cannot choose between them. The complete answer is 60 percent if duplicates are always crawled in pairs and 20 percent if each URL is sampled on its own.

**Problem 3 (how large a sketch).** How many hash functions are needed to estimate a Jaccard coefficient of 0.9 with a standard error of 0.02? How many for a coefficient of 0.5? What standard errors does a sketch of 200 give?

The standard error is $\sqrt{J(1-J)/m}$. Requiring it to be at most $e$ and solving for $m$ gives $m \ge J(1-J)/e^2$.

- For $J = 0.9$: $m \ge 0.9 \times 0.1 / 0.0004 = 225$.
- For $J = 0.5$: $m \ge 0.5 \times 0.5 / 0.0004 = 625$.

With $m = 200$ the standard errors are $\sqrt{0.09/200} = 0.021$ at $J = 0.9$ and $\sqrt{0.25/200} = 0.035$ at $J = 0.5$. The product $J(1-J)$ is largest at $J = 1/2$, so a sketch is least precise for pairs that share half their shingles and most precise near 0 and 1. Near-duplicates have $J$ close to 1, where 200 values go furthest.

**Problem 4 (choosing the bands).** A system has sketches of 200 values and wants to compare nearly all pairs with $J \ge 0.8$ and few pairs with $J \le 0.5$. Compare 20 bands of 10, 25 bands of 8 and 10 bands of 20.

Evaluate $f(s) = 1 - (1 - s^r)^b$ for each:

| Bands × values | $(1/b)^{1/r}$ | $f(0.5)$ | $f(0.7)$ | $f(0.8)$ | $f(0.9)$ |
|---|---|---|---|---|---|
| 25 × 8 | 0.669 | 0.093 | 0.773 | 0.990 | 1.000 |
| 20 × 10 | 0.741 | 0.019 | 0.436 | 0.897 | 0.9998 |
| 10 × 20 | 0.891 | 0.000 | 0.008 | 0.109 | 0.726 |

For example, with 25 bands of 8, $0.8^8 = 0.168$, so one band fails with probability $0.832$, all 25 fail with probability $0.832^{25} = 0.010$, and $f(0.8) = 0.990$.

Ten bands of 20 will not do: their threshold is near 0.89, and they compare only 11 percent of the pairs at 0.8. Twenty bands of 10 miss about one pair in ten at 0.8. Twenty-five bands of 8 catch 99 percent of them, at the price of comparing 9 percent of the pairs at 0.5 where twenty bands of 10 compare 2 percent. If missing a near-duplicate is the costlier error, 25 bands of 8 is the choice. The rule is to put the threshold $(1/b)^{1/r}$ below the similarity that must be caught, by enough that the curve has finished rising there.

**Problem 5 (blocks for a larger distance).** Fingerprints of 64 bits are to be searched for matches within $k = 7$ bits by the method of blocks. How many blocks are needed, how long is each, and how many of 8 billion random fingerprints share one block with a query?

The counting argument needs $k + 1 = 8$ blocks, so that 7 differing bits must leave one block untouched. Eight blocks of 64 bits have 8 bits each. A given 8-bit block is shared by a fraction $2^{-8}$ of random fingerprints, about $8 \times 10^9 / 256 = 31$ million of 8 billion, and there are 8 probes. Each probe returns 256 times as many candidates as a 16-bit block does. That is why the method suits small $k$, such as the 3 that Manku and colleagues used.

## Sketches make resemblance cheap; what is compared decides what counts as a copy

The estimation problem has exact answers. Under a uniformly random ordering of the shingles, a MinHash position agrees with probability equal to the Jaccard coefficient, and each method on this page replaces a comparison too costly to make either with a random event whose probability is a known function of the similarity or, for the block search, with a guarantee that no match within $k$ bits is missed. What none of them settles is which text to compare. Shingles count words in order, so two scattered edits cut the crawler sentences to 1/3 while their simhash fingerprints still agree in 57 of 64 bits. Both methods count whatever text a page holds, template included. Henzinger's precision varied more with whether the two pages came from the same site than with the method, 0.34 and 0.36 within a site against 0.86 and 0.90 across sites (2006, §3.2, §3.3), and she attributes the same-site failures mostly to boilerplate (§4). On this site the navigation and footer raised the mean and the largest coefficient a little.

[[locality-sensitive-hashing|Locality-Sensitive Hashing]] takes the MinHash, banding and random-hyperplane results from this page to the query setting, defines sensitive families in general and measures the index on word vectors. [[distributed-crawling|Distributed Crawling and Connectivity Servers]] partitions content fingerprints across crawler nodes by their value, since copies cross hosts. [[monitoring-websites|Monitoring Websites]] fingerprints only the part of a page that matters. [[how-web-search-answers-a-query|How a Web Search Engine Answers a Query]] places duplicate removal in the path of a query, and [[result-diversification|Result Diversification]] handles at query time the results that resemble each other without being copies. Duplicates are one way the web wastes a crawl and change is another: [[crawl-freshness|Freshness and Recrawling]] works out how often each page should be revisited when the budget of fetches is fixed.

## References

- Broder, A. Z. (1997). On the resemblance and containment of documents. In *Proceedings of Compression and Complexity of Sequences 1997*, 21–29. IEEE. Authors' version.
- Broder, A. Z., Glassman, S. C., Manasse, M. S., and Zweig, G. (1997). Syntactic clustering of the web. *Computer Networks and ISDN Systems*, 29(8–13), 1157–1166. Proceedings of the Sixth International World Wide Web Conference; HTML version at the conference archive (archives.iw3c2.org), whose section numbers the page follows.
- Charikar, M. S. (2002). Similarity estimation techniques from rounding algorithms. In *Proceedings of STOC 2002*, 380–388.
- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, section 3.7. Addison-Wesley.
- Goemans, M. X., and Williamson, D. P. (1995). Improved approximation algorithms for maximum cut and satisfiability problems using semidefinite programming. *Journal of the ACM*, 42(6), 1115–1145. Cited from Charikar (2002).
- Henzinger, M. (2006). Finding near-duplicate web pages: A large-scale evaluation of algorithms. In *Proceedings of the 29th Annual International ACM SIGIR Conference*, 284–291.
- Indyk, P., and Motwani, R. (1998). Approximate nearest neighbors: Towards removing the curse of dimensionality. In *Proceedings of STOC 1998*, 604–613. Cited from Charikar (2002).
- Leskovec, J., Rajaraman, A., and Ullman, J. D. (2020). *Mining of Massive Datasets* (3rd ed.), chapter 3. Cambridge University Press. Chapter 3 as posted at mmds.org (ch3n.pdf), consulted 21 December 2026 through an Internet Archive copy; section numbers follow it.
- Manku, G. S., Jain, A., and Das Sarma, A. (2007). Detecting near-duplicates for web crawling. In *Proceedings of WWW 2007*, 141–150.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 19.6. Cambridge University Press. Online edition (2009); theorem and exercise numbers follow it.
