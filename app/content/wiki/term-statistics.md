---
title: Term Statistics: Zipf's Law and Heaps' Law
summary: How term frequencies are distributed in a collection and how vocabulary grows with collection size. Zipf's law, Heaps' law, collection and document frequency, and what the two laws imply for stop words, indexing, and compression.
tags: information retrieval, text processing, statistics, Zipf's law
topic: text-processing-and-indexing
---

In any large body of text, a few words do most of the work. If the frequencies of the 400,000 distinct terms in a collection followed Zipf's law exactly, the single most frequent term would account for about 7 percent of all tokens. The ten most frequent would account for about 22 percent, and the hundred most frequent for nearly 39 percent. Half of all the tokens in the collection would come from just 474 terms, about a tenth of a percent of the vocabulary. The other 399,500 terms would share the remaining half, and most of them would occur only a handful of times.

Two empirical regularities describe this situation. **Zipf's law** describes how frequencies are distributed across the vocabulary. **Heaps' law** describes how the vocabulary grows as the collection grows. Neither is exact, but both hold well enough across languages and collections to guide the design of nearly every component in this topic: which words to treat as [[stop-words|stop words]], how large the dictionary will become, and why [[index-compression|compression]] works.

## Two kinds of frequency

Two frequency counts recur throughout retrieval, and they behave differently:

- The **collection frequency** $\mathit{cf}_t$ of a term $t$ is the total number of times it occurs in the collection, counting every token.
- The **document frequency** $\mathit{df}_t$ is the number of documents that contain $t$ at least once.

They can diverge sharply. Manning, Raghavan, and Schütze (2008, §6.2.1) give an example from the Reuters collection. *Try* and *insurance* have almost the same collection frequency, 10,422 and 10,440 occurrences. But *try* occurs in 8,760 documents and *insurance* in only 3,997. *Try* is spread thinly across many documents, while *insurance* is concentrated in fewer documents that use it repeatedly, which is the pattern of a word that indicates what a document is about. Document frequency captures that difference and collection frequency does not, which is why [[tf-idf|inverse document frequency]] is computed from $\mathit{df}$. Zipf's law is usually stated in terms of collection frequency.

## Zipf's law

Sort the terms of a collection by collection frequency, so that the most frequent has rank 1, the next rank 2, and so on. George Kingsley Zipf (1949) observed that frequency is roughly inversely proportional to rank:

$$\mathit{cf}_i \propto \frac{1}{i},$$

where $\mathit{cf}_i$ is the collection frequency of the term at rank $i$. The second most frequent term occurs about half as often as the first, the third about a third as often, and so on. Taking logarithms gives $\log \mathit{cf}_i = \log c - \log i$ for some constant $c$, so on a plot with logarithmic axes the terms fall close to a straight line with slope $-1$. Real collections deviate from the line at both ends, with the very top ranks and the long tail usually falling below it. Mandelbrot proposed a better-fitting generalization, $\mathit{cf}_i = P(i + \rho)^{-B}$, with parameters fitted to each collection. The simple form is accurate enough for reasoning about index design (Manning, Raghavan, and Schütze, 2008, §5.1.2).

### Where the numbers above come from

If $\mathit{cf}_i = c/i$ for a vocabulary of $M$ terms, the total number of tokens is

$$T = \sum_{i=1}^{M} \frac{c}{i} = c \, H_M,$$

where $H_M = 1 + \tfrac{1}{2} + \dots + \tfrac{1}{M}$ is the $M$-th harmonic number, approximately $\ln M + 0.577$. The fraction of all tokens contributed by the top $k$ terms is therefore $H_k / H_M$. For $M = 400{,}000$, $H_M \approx 13.48$, and:

| Top $k$ terms | $H_k$ | Share of all tokens |
|---|---|---|
| 1 | 1.00 | 7.4% |
| 10 | 2.93 | 21.7% |
| 100 | 5.19 | 38.5% |
| 1,000 | 7.49 | 55.5% |

The cumulative share first reaches one half at rank 474. These figures describe an idealized collection, but real ones are similar: a short list of function words such as *the*, *of*, *and*, and *to* accounts for a large fraction of all text.

### The long tail

Zipf's law also predicts how many terms are rare. If a term's rank is approximately $c/f$ when its frequency is $f$, then the number of terms with frequency exactly $f$ is approximately

$$\frac{c}{f} - \frac{c}{f+1} = \frac{c}{f(f+1)}.$$

The rarest terms, with frequency 1, sit at rank about $c$, so the vocabulary has about $c$ terms, and the proportion of the vocabulary occurring exactly $f$ times is about $1/(f(f+1))$: one half for $f = 1$, one sixth for $f = 2$, one twelfth for $f = 3$. This is an idealized estimate. Real frequencies are integers, and the tail of a finite collection is shaped by sampling and by text processing, so measured proportions differ. Croft, Metzler, and Strohman (2010, §4.2) use this argument to conclude that about half of the distinct terms in a large collection occur only once. Such terms are called **hapax legomena**. They include genuine rare words, but also names, misspellings, codes, and tokenization accidents, and they make up much of the dictionary while contributing very little to the postings.

### Consequences for indexing

The shape of the distribution explains several design decisions:

- **Stop words.** The handful of terms at the top of the ranking are mostly function words, occur in nearly every document, and have the longest postings lists. Removing them was historically the cheapest way to shrink an index. The [[stop-words|stop words]] article discusses why that trade is less attractive today.
- **Luhn's significance band.** Hans Peter Luhn (1958) argued that the words most useful for representing a document's content lie in the middle of the frequency range. The most frequent words are too common to discriminate between documents, and the rarest are too infrequent to be reliable. Term weighting schemes such as [[tf-idf|TF-IDF]] later replaced fixed frequency cut-offs with continuous weights that express the same idea.
- **Skewed postings.** A few postings lists are enormous and most are tiny. Compression methods are designed around this: the long lists of frequent terms contain many small gaps between document numbers, which can be stored in very few bits.

## Heaps' law

How many distinct terms should a collection of a given size be expected to contain? Harold Heaps (1978) described the relationship that now bears his name:

$$M = k \, T^{b},$$

where $M$ is the vocabulary size, $T$ is the number of tokens in the collection, and $k$ and $b$ are parameters fitted to the collection. Typical values are $30 \le k \le 100$ and $b \approx 0.5$ (Manning, Raghavan, and Schütze, 2008, §5.1.1). On logarithmic axes this too is a straight line, with slope $b$.

For the Reuters RCV1 collection, Manning, Raghavan, and Schütze fit $k = 44$ and $b = 0.49$. For the first 1,000,020 tokens the law predicts

$$M = 44 \times 1{,}000{,}020^{0.49} \approx 38{,}323$$

distinct terms. The actual count is 38,365, a close fit. Extrapolating to the whole collection, which the textbook describes as about $10^{8}$ tokens, predicts

$$M = 44 \times (10^{8})^{0.49} \approx 365{,}976$$

terms, close to the collection's actual vocabulary of about 400,000 terms.

### Consequences for indexing

The important property of Heaps' law is that $b < 1$ but $b > 0$. Vocabulary grows more slowly than the collection, roughly with its square root, but under the law it never stops growing. Doubling a collection's size increases its vocabulary by a factor of about $2^{0.5} \approx 1.4$. New names, products, technical terms, and misspellings keep appearing however much text has already been seen. This has practical consequences:

- **Dictionary size.** The dictionary of a large collection does not level off at the size of a natural-language vocabulary. A web-scale index has hundreds of millions of distinct terms, and the dictionary must be designed to hold them, which is one motivation for [[index-compression|dictionary compression]].
- **Dynamic indexes.** A system that adds documents over time will keep encountering terms it has never seen, so an indexer cannot fix its vocabulary in advance. The [[index-construction|index construction]] algorithms are designed with this in mind.
- **Out-of-vocabulary queries.** A query term absent from the dictionary is common, not exceptional. Systems respond with [[spelling-correction|spelling correction]], or, in neural models, with the [[tokenization|subword tokenization]] described earlier.

## Measuring them on a collection

Both laws are straight lines on logarithmic axes, so their parameters can be estimated by linear regression on the logarithms. A least-squares fit in log space is a quick diagnostic, not a rigorous estimate of a power-law exponent: its result depends on which ranks are included, and the many tied low-frequency terms in the tail pull on the slope. The following code fits both to a list of texts large enough to give several Heaps' law checkpoints:

```python
import re
from collections import Counter

import numpy as np


def tokens(text):
    return re.findall(r"[a-z]+", text.lower())


def zipf_slope(counts):
    freqs = np.array(sorted(counts.values(), reverse=True), dtype=float)
    ranks = np.arange(1, len(freqs) + 1)
    slope, _ = np.polyfit(np.log10(ranks), np.log10(freqs), 1)
    return slope


def heaps_fit(stream, every=1000):
    seen, xs, ys = set(), [], []
    for i, tok in enumerate(stream, 1):
        seen.add(tok)
        if i % every == 0:
            xs.append(i)
            ys.append(len(seen))
    b, log_k = np.polyfit(np.log10(xs), np.log10(ys), 1)
    return 10 ** log_k, b


texts = [...]  # the documents, as a list of strings
stream = [t for text in texts for t in tokens(text)]
counts = Counter(stream)
print(zipf_slope(counts), heaps_fit(stream))
```

Applied to the articles of this wiki, at a point when it held 28 articles and 51,444 tokens, the code found 4,985 distinct terms. The ten most frequent were *the*, *and*, *a*, *of*, *in*, *is*, *to*, *that*, *for*, and *it*, all function words. 36 percent of the terms occurred exactly once. The fitted Zipf slope was $-1.18$, close to the ideal $-1$. Heaps' law fit with $k \approx 3.8$ and $b \approx 0.67$, outside the typical ranges given above, which is what one should expect from a collection this small and this uniform in subject and style. Parameters fitted on a small sample are poor guides to a large collection. That is one reason textbooks quote values from collections such as RCV1.

## How the two laws relate

Zipf's law and Heaps' law are not independent. A vocabulary with a long tail of rare terms is exactly a vocabulary that keeps growing, because every new stretch of text draws some terms from that tail for the first time. Under suitable assumptions, Heaps' law can be derived from a Zipf-like frequency distribution (van Leijenhorst and van der Weide, 2005). Together they describe the basic statistical situation every indexer faces. A small set of terms accounts for most of the text and the longest postings lists. A vast and still-growing set of rare terms accounts for most of the vocabulary. The [[inverted-index|inverted index]], its construction, and its compression are all shaped by having to handle both at once.

## References

- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, section 4.2. Addison-Wesley.
- Heaps, H. S. (1978). *Information Retrieval: Computational and Theoretical Aspects*. Academic Press.
- Luhn, H. P. (1958). The automatic creation of literature abstracts. *IBM Journal of Research and Development*, 2(2), 159–165.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 5.1 and 6.2. Cambridge University Press.
- van Leijenhorst, D. C., and van der Weide, T. P. (2005). A formal derivation of Heaps' Law. *Information Sciences*, 170(2–4), 263–272.
- Zipf, G. K. (1949). *Human Behavior and the Principle of Least Effort*. Addison-Wesley.
