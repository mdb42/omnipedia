---
title: Term Statistics: Zipf's Law and Heaps' Law
summary: How term frequencies are distributed in a collection and how vocabulary grows with collection size. Zipf's law, Heaps' law, collection and document frequency, and what the two laws imply for stop words, indexing, and compression.
tags: information retrieval, text processing, statistics, Zipf's law
topic: text-processing-and-indexing
---

Tokenize the 10,788 news stories of Reuters-21578, the collection this topic uses for its measurements, and count. There are 1,330,267 tokens and 29,187 distinct terms. The single word *the* accounts for 5.2 percent of all the tokens. Half of all the tokens come from just 109 terms, 0.37 percent of the vocabulary. At the other end, 10,559 terms occur exactly once. Why is the distribution so lopsided, and how many distinct terms should a collection of a given size be expected to contain?

Two empirical regularities answer these questions. **Zipf's law** describes how frequencies are distributed across the vocabulary. **Heaps' law** describes how the vocabulary grows as the collection grows. Neither is exact, but both hold well enough across languages and collections to guide the design of nearly every component in this topic: which words to treat as [[stop-words|stop words]], how large the dictionary will become, and why [[index-compression|compression]] works.

Here is the route. First we separate two ways of counting a term, by occurrences and by documents. Then we state Zipf's law, derive what it predicts for an idealized collection, and test it on Reuters, including its long tail of rare terms. Next we do the same for Heaps' law, and see how far its predictions can be trusted. Finally we show that the two laws are two views of one fact. The code that fits both laws is at the end.

## Two kinds of frequency

What does "how common is a term" mean? Two frequency counts recur throughout retrieval, and they behave differently:

- The **collection frequency** $\mathit{cf}_t$ of a term $t$ is the total number of times it occurs in the collection, counting every token.
- The **document frequency** $\mathit{df}_t$ is the number of documents that contain $t$ at least once.

They can diverge sharply. Manning, Raghavan, and Schütze (2008, §6.2.1) give an example from the Reuters collection. *Try* and *insurance* have almost the same collection frequency, 10,422 and 10,440 occurrences. But *try* occurs in 8,760 documents and *insurance* in only 3,997.

**Check your understanding.** Which of the two words is the better clue to what a document is about?

*Insurance*. *Try* is spread thinly across many documents, about once each. *Insurance* is concentrated in fewer documents that use it repeatedly, which is the pattern of a word that indicates a document's subject. Document frequency captures that difference and collection frequency does not. That is why [[tf-idf|inverse document frequency]] is computed from $\mathit{df}$.

Zipf's law is usually stated in terms of collection frequency.

### The two counts in Reuters-21578

The rest of this article measures both laws on one real collection, so it helps to see the two counts there first. **Reuters-21578** (Lewis, 1997) is an older and much smaller Reuters newswire collection than RCV1, the one the textbook uses. In the version distributed with the NLTK toolkit, it has 10,788 news stories from 1987. Lowercasing the text and taking every maximal run of letters as a token gives the 1,330,267 tokens and 29,187 distinct terms counted above. Some of its terms (ratios rounded to one decimal):

| Term | $\mathit{cf}$ | $\mathit{df}$ | $\mathit{cf}/\mathit{df}$ |
|---|---|---|---|
| the | 69,277 | 6,951 | 10.0 |
| said | 25,383 | 6,784 | 3.7 |
| mln | 18,623 | 4,849 | 3.8 |
| dlrs | 12,417 | 4,226 | 2.9 |
| oil | 3,272 | 1,038 | 3.2 |
| zinc | 115 | 50 | 2.3 |

The ratio $\mathit{cf}/\mathit{df}$ is the average number of occurrences in the documents that contain the term.

- *The* occurs in 64 percent of the stories and about ten times in each.
- *Said* is nearly as widespread, since almost every news story reports what someone said, but appears fewer times per story.
- *Mln* (million) and *dlrs* (dollars) are the house abbreviations of a financial newswire.

A term's rank by $\mathit{cf}$ and its rank by $\mathit{df}$ can therefore differ. The choice matters whenever a list of "most common words" is drawn up.

## Zipf's law

How fast does frequency fall as we move down the ranking? Sort the terms of a collection by collection frequency, so that the most frequent has rank 1, the next rank 2, and so on. George Kingsley Zipf (1949) observed that frequency is roughly inversely proportional to rank:

$$\mathit{cf}_i \propto \frac{1}{i},$$

where $\mathit{cf}_i$ is the collection frequency of the term at rank $i$. In plain words, the second most frequent term occurs about half as often as the first, the third about a third as often, and so on.

Taking logarithms gives $\log \mathit{cf}_i = \log c - \log i$ for some constant $c$. On a plot with logarithmic axes, the terms therefore fall close to a straight line with slope $-1$. Real collections deviate from the line at both ends, with the very top ranks and the long tail usually falling below it. Mandelbrot proposed a better-fitting generalization, $\mathit{cf}_i = P(i + \rho)^{-B}$, with parameters $P$, $\rho$, and $B$ fitted to each collection. The simple form is accurate enough for reasoning about index design (Manning, Raghavan, and Schütze, 2008, §5.1.2).

### What the law predicts for an ideal collection

How much of the text do the top terms carry, if the law holds exactly? Here is the idea in one sentence: under $\mathit{cf}_i = c/i$, every share is a ratio of two partial sums of $1 + \tfrac{1}{2} + \tfrac{1}{3} + \dots$, so it depends only on the vocabulary size.

**The formal version.** If $\mathit{cf}_i = c/i$ for a vocabulary of $M$ terms, the total number of tokens is

$$T = \sum_{i=1}^{M} \frac{c}{i} = c \, H_M,$$

where $H_M = 1 + \tfrac{1}{2} + \dots + \tfrac{1}{M}$ is the $M$-th harmonic number, approximately $\ln M + 0.577$. The fraction of all tokens contributed by the top $k$ terms is therefore $H_k / H_M$.

Take a vocabulary the size of RCV1's, $M = 400{,}000$, for which $H_M \approx 13.48$:

| Top $k$ terms | $H_k$ | Share of all tokens |
|---|---|---|
| 1 | 1.00 | 7.4% |
| 10 | 2.93 | 21.7% |
| 100 | 5.19 | 38.5% |
| 1,000 | 7.49 | 55.5% |

So the single most frequent term would account for about 7 percent of all tokens. The ten most frequent would account for about 22 percent, and the hundred most frequent for nearly 39 percent. The cumulative share first reaches one half at rank 474. Half of all the tokens in the collection would come from just 474 terms, about a tenth of a percent of the vocabulary. The other 399,500 terms would share the remaining half, and most of them would occur only a handful of times.

These figures describe an idealized collection, but real ones are similar. A short list of function words such as *the*, *of*, *and*, and *to* accounts for a large fraction of all text.

Two steps in this calculation deserve a word.

- **The constant is not free.** Once the vocabulary is fixed, setting the total to $T$ forces $c = T / H_M$. The most frequent term's share of the collection is therefore $1/H_M$. A larger vocabulary means a larger $H_M$ and a smaller share for every term.
- **The approximation for $H_M$.** It comes from comparing the sum with the integral $\int_1^M dx/x = \ln M$. The sum overshoots the integral by a nearly constant amount, which tends to the Euler–Mascheroni constant $\gamma \approx 0.5772$ as $M$ grows. For $M = 400{,}000$ the approximation gives $12.899 + 0.577 = 13.476$, the same as the exact sum to three decimals.

**Check your understanding.** Reuters-21578 has a vocabulary of 29,187 terms, not 400,000. Under an ideal Zipf law, would its most frequent term carry a larger or a smaller share of the tokens than 7.4 percent?

Larger. The share is $1/H_M$, and a smaller vocabulary has a smaller harmonic number. For $M = 29{,}187$, $H_M = 10.859$, so the share is 9.2 percent. The next section compares that with what *the* actually carries.

### Zipf's law on a real collection

Back to Reuters. Sorting its 29,187 terms by collection frequency and plotting frequency against rank on logarithmic axes gives the figure below.

{{figure: zipf-reuters.svg | Rank against collection frequency for the 29,187 terms of Reuters-21578, both axes logarithmic. Notice that through the middle ranks the points follow a straight line of slope close to minus one, as Zipf's law predicts. The top few ranks fall below that line, and the tail of terms occurring only a few times falls away more steeply, in flat steps because frequencies are whole numbers. A least-squares line through all the points is pulled to a slope of about minus 1.56 by the tens of thousands of tail terms.}}

Three features of the plot recur in nearly every collection:

- **The middle is close to Zipf.** A least-squares line through ranks 10 to 1,000 has slope $-0.974$. Over that range the product $i \cdot \mathit{cf}_i$ is roughly constant, which is what $\mathit{cf}_i = c/i$ says. Divided by $T$ to make it a share, the product is $0.112$ for *said* (rank 6), $0.116$ for *oil* (rank 47), and $0.114$ for *zinc* (rank 1,314).
- **The head is flatter.** *The* has a share of $0.052$, not $0.11$. The most frequent words occur less often than a line through the middle predicts.
- **The tail is steeper.** Beyond about rank 1,000 the points fall away faster than slope $-1$; a fit to ranks 3,000 to 10,000 has slope $-1.69$. The tail ends in horizontal steps at frequencies 3, 2, and 1, since many terms share each small integer frequency. These tied terms are so numerous that a line fitted through every point is dominated by them and has slope $-1.557$. That is why the fit in the [code at the end](#measuring-them-on-a-collection) depends so much on which ranks it includes.

The cumulative shares show the same picture. The ideal column uses $H_k / H_M$ with the collection's own vocabulary size, $M = 29{,}187$, for which $H_M = 10.859$ (all shares rounded to one decimal):

| Top $k$ terms | Ideal Zipf | Reuters-21578 |
|---|---|---|
| 1 | 9.2% | 5.2% |
| 10 | 27.0% | 22.3% |
| 100 | 47.8% | 49.1% |
| 1,000 | 68.9% | 79.2% |

The real head is lighter than the ideal one, and the real tail is lighter still, so the middle ranks carry more of the text than Zipf predicts. Half of all tokens come from the 109 most frequent terms, 0.37 percent of the vocabulary.

### The long tail

The head carries the tokens. Where does the vocabulary sit? Zipf's law also predicts how many terms are rare. Here is the plan of the derivation. Turned around, the law says how many terms have at least a given frequency. Subtracting two such counts gives the number with exactly that frequency.

**The formal version.** If a term's frequency is $f$, its rank is about $c/f$. That rank is also the number of terms whose frequency is at least $f$, since they are exactly the terms ranked above it. The terms with frequency exactly $f$ are those with frequency at least $f$ minus those with frequency at least $f + 1$:

$$\frac{c}{f} - \frac{c}{f+1} = \frac{c}{f(f+1)}.$$

The rarest terms, with frequency 1, sit at rank about $c$, so the vocabulary has about $c$ terms. The proportion of the vocabulary occurring exactly $f$ times is therefore about $1/(f(f+1))$: one half for $f = 1$, one sixth for $f = 2$, one twelfth for $f = 3$.

This is an idealized estimate. Real frequencies are integers, and the tail of a finite collection is shaped by sampling and by text processing, so measured proportions differ. Croft, Metzler, and Strohman (2010, §4.2) use this argument to conclude that about half of the distinct terms in a large collection occur only once. Such terms are called **hapax legomena**. They include genuine rare words, but also names, misspellings, codes, and tokenization accidents. They make up much of the dictionary while contributing very little to the postings.

Reuters-21578 can be compared with the prediction directly (proportions of the vocabulary, rounded to three decimals):

| Frequency $f$ | Terms | Share of vocabulary | Ideal $1/(f(f+1))$ |
|---|---|---|---|
| 1 | 10,559 | 0.362 | 0.500 |
| 2 | 4,212 | 0.144 | 0.167 |
| 3 | 2,347 | 0.080 | 0.083 |
| 4 | 1,639 | 0.056 | 0.050 |
| 5 | 1,081 | 0.037 | 0.033 |

From $f = 3$ on, the prediction is close. At $f = 1$ it is too high, the same shortfall seen in the 36 percent of this wiki's terms that occur once, reported at the end. The 10,559 hapax legomena are 36 percent of the dictionary but only 0.8 percent of the tokens.

A random sample of 25 of them shows the mixture described above:

- misspellings (*certian*, *microgrpahics*);
- surnames and company names (*haarmann*, *jepson*, *sobey*);
- ticker-like codes (*cvsi*, *rhds*);
- ordinary but uncommon words (*augers*, *custody*, *unflappable*).

### Consequences of Zipf's law for indexing

What does the shape of the distribution mean for an index? It explains several design decisions:

- **Stop words.** The handful of terms at the top of the ranking are mostly function words. They occur in nearly every document and have the longest postings lists. Removing them was historically the cheapest way to shrink an index. The [[stop-words|stop words]] article discusses why that trade is less attractive today.
- **Luhn's significance band.** Hans Peter Luhn (1958) argued that the words most useful for representing a document's content lie in the middle of the frequency range. The most frequent words are too common to discriminate between documents, and the rarest are too infrequent to be reliable. Term weighting schemes such as [[tf-idf|TF-IDF]] later replaced fixed frequency cut-offs with continuous weights that express the same idea.
- **Skewed postings.** A few postings lists are enormous and most are tiny. In Reuters-21578, the 97 terms that occur in at least 1,000 stories hold 33 percent of all postings. The 12,769 terms that occur in exactly one story hold under 2 percent. Compression methods are designed around this: the long lists of frequent terms contain many small gaps between document numbers, which can be stored in very few bits. The [[index-compression|index compression]] article measures the effect on the same collection.

## Heaps' law

Zipf's law describes a collection of fixed size. What happens to the vocabulary as the collection grows? Harold Heaps (1978) described the relationship that now bears his name:

$$M = k \, T^{b},$$

where $M$ is the vocabulary size, $T$ is the number of tokens in the collection, and $k$ and $b$ are parameters fitted to the collection. Typical values are $30 \le k \le 100$ and $b \approx 0.5$ (Manning, Raghavan, and Schütze, 2008, §5.1.1). On logarithmic axes this too is a straight line, with slope $b$.

For the Reuters RCV1 collection, Manning, Raghavan, and Schütze fit $k = 44$ and $b = 0.49$. For the first 1,000,020 tokens the law predicts

$$M = 44 \times 1{,}000{,}020^{0.49} \approx 38{,}323$$

distinct terms. The actual count is 38,365, a close fit. Extrapolating to the whole collection, which the textbook describes as about $10^{8}$ tokens, predicts

$$M = 44 \times (10^{8})^{0.49} \approx 365{,}976$$

terms, close to the collection's actual vocabulary of about 400,000 terms.

### Heaps' law on a real collection

Back to Reuters-21578. Reading its stories in order of their Reuters identifiers, which is roughly the order in which they were filed, and recording the vocabulary size after every 1,000 tokens gives 1,330 checkpoints. A least-squares line through their logarithms gives

$$M = 17.6 \, T^{0.527}.$$

The exponent is close to the textbook's typical value. The constant is below the typical range of 30 to 100. The two parameters are not independent. A line in log space that is slightly steeper must start lower to pass through the same points, so a larger $b$ comes with a smaller $k$, as the fit to part of the collection below also shows.

With $T = 1{,}330{,}267$ the fit predicts $17.6 \times 1{,}330{,}267^{0.527} \approx 29{,}550$ terms, against 29,187 observed. (The computation uses the unrounded parameters, $k = 17.62$ and $b = 0.5267$.)

{{figure: heaps-reuters.svg | Vocabulary size against tokens read for Reuters-21578. Left, on ordinary axes: notice that the vocabulary keeps rising through the whole collection, more slowly as it grows. A Heaps fit to all the checkpoints (dashed) follows the curve closely, but a fit to only the first 10 percent of the tokens (dotted) predicts about 37,400 terms at the end, 28 percent too many. With the tokens shuffled into random order, the vocabulary grows faster at first. Right, on logarithmic axes: the curve is close to a straight line of slope 0.527.}}

**Check your understanding.** Suppose Reuters-21578 were twice as large, with the same kind of text. By roughly what factor would its vocabulary grow?

By about 1.44. Since $M$ grows as $T^{b}$, multiplying the collection by a factor $m$ multiplies the vocabulary by $m^{b}$, and $2^{0.527} \approx 1.44$. The table extends the prediction further:

| Collection size | Tokens | Predicted vocabulary | Growth factor $m^{0.527}$ |
|---|---|---|---|
| Reuters-21578 | 1.33 million | 29,550 | 1 |
| twice as large | 2.66 million | 42,567 | 1.44 |
| ten times | 13.3 million | 99,341 | 3.36 |
| a hundred times | 133 million | 333,959 | 11.30 |

A hundred times the text yields only about eleven times the vocabulary.

### How far can the law be trusted?

This kind of extrapolation is also where the law is weakest. Fitting only the first 10 percent of the collection (133,000 tokens) gives $k = 7.6$ and $b = 0.603$. That predicts 37,442 terms for the whole collection, instead of the 29,187 observed.

Why is the exponent fitted on a small sample too large? Because the curve is not quite straight on logarithmic axes. Its slope is steeper over the first few thousand tokens, when even common words are still appearing for the first time. It flattens as the collection grows, as the right-hand panel of the figure shows. Extrapolations over two orders of magnitude, like the RCV1 one above, deserve the same caution even when they turn out well.

The order of the text matters as well. Shuffling all the tokens of the collection into a random order destroys the grouping of words into stories and of stories into weeks of news. Refitting then gives $b = 0.465$ (median over 30 shuffles with different random seeds, interquartile range 0.463 to 0.467). Halfway through the shuffled stream, the vocabulary already holds a median of 22,387 terms, against 20,553 in the original order.

In real text, rare words cluster. A story about a company names it several times, and a news event introduces its vocabulary at the time it happens. New terms are therefore revealed later than random sampling would reveal them, and the real curve keeps climbing longer.

### Consequences of Heaps' law for indexing

The important property of Heaps' law is that $b < 1$ but $b > 0$. Vocabulary grows more slowly than the collection, roughly with its square root, but under the law it never stops growing. Doubling a collection's size increases its vocabulary by a factor of about $2^{0.5} \approx 1.4$. New names, products, technical terms, and misspellings keep appearing however much text has already been seen. This has practical consequences:

- **Dictionary size.** The dictionary of a large collection does not level off at the size of a natural-language vocabulary. A web-scale index has hundreds of millions of distinct terms, and the dictionary must be designed to hold them. That is one motivation for [[index-compression|dictionary compression]].
- **Dynamic indexes.** A system that adds documents over time will keep encountering terms it has never seen, so an indexer cannot fix its vocabulary in advance. The [[index-construction|index construction]] algorithms are designed with this in mind.
- **Out-of-vocabulary queries.** A query term absent from the dictionary is common, not exceptional. Systems respond with [[spelling-correction|spelling correction]], or, in neural models, with [[tokenization|subword tokenization]].

## How the two laws relate

Are these two separate facts about text? No. A vocabulary with a long tail of rare terms is exactly a vocabulary that keeps growing, because every new stretch of text draws some terms from that tail for the first time. Under suitable assumptions, Heaps' law can be derived from a Zipf-like frequency distribution (van Leijenhorst and van der Weide, 2005).

A rough version of the argument shows where the exponent comes from. In one sentence: after $T$ tokens we have seen roughly the terms we expected to see at least once, and how many those are depends on how fast the Zipf curve falls.

**The formal version.** Suppose text is generated by drawing each token independently, with the term of rank $r$ drawn with probability $p_r = r^{-s}/Z$. Here $s > 1$ is the Zipf exponent, and $Z$ makes the probabilities sum to one. After $T$ tokens, a term of rank $r$ is expected to have occurred $T p_r$ times.

1. Terms with $T p_r$ well above 1 have almost certainly been seen. Terms with $T p_r$ well below 1 have almost certainly not. The vocabulary is therefore roughly the set of ranks up to the point $r^{*}$ where $T p_{r^{*}} = 1$.
2. Solving $T (r^{*})^{-s} / Z = 1$ gives $r^{*} = (T/Z)^{1/s}$.
3. The terms beyond $r^{*}$ that have been seen anyway contribute about $\sum_{r > r^{*}} T p_r \approx \frac{T}{Z} \int_{r^{*}}^{\infty} x^{-s}\,dx = \frac{r^{*}}{s-1}$. This has the same form, so it changes the constant but not the exponent.

So $M \approx k\,T^{1/s}$: Heaps' law, with $b = 1/s$.

**Check your understanding.** Which gives slower vocabulary growth: a steep Zipf curve, in which rare terms are very rare, or a shallow one?

The steep one. A larger $s$ means a smaller $b = 1/s$. When rare terms are rarer, fewer of them turn up in each new stretch of text.

A simulation checks the argument. Drawing a million tokens from such a distribution over two million ranks, and fitting Heaps' law by least squares in log space as for Reuters, gives $b = 0.661$ for $s = 1.5$ and $b = 0.502$ for $s = 2$. These are medians over 30 seeds, with interquartile ranges 0.658 to 0.664 and 0.495 to 0.507, against predictions of 0.667 and 0.5.

Real text is not drawn independently, as the shuffling experiment showed, and its rank-frequency curve is not one straight line. So the relation explains the form of Heaps' law better than it predicts a particular collection's exponent.

## What we have learned

Together the two laws describe the basic statistical situation every indexer faces. A small set of terms accounts for most of the text and the longest postings lists: in Reuters, 109 terms carry half the tokens. A vast and still-growing set of rare terms accounts for most of the vocabulary: 36 percent of the Reuters dictionary occurs once, and a collection a hundred times larger would hold about eleven times the vocabulary. The [[inverted-index|inverted index]], its construction, and its compression are all shaped by having to handle both at once.

The head of the ranking raises an immediate question. Its top terms are *the*, *of*, *to*, and also *said* and *mln*, words that appear in most stories and say little about any one of them. Should an index keep them at all? The next article, [[stop-words|Stop Words]], measures what removing them saves and what it costs.

## Measuring them on a collection

Both laws are straight lines on logarithmic axes, so their parameters can be estimated by linear regression on the logarithms. A least-squares fit in log space is a quick diagnostic, not a rigorous estimate of a power-law exponent. Its result depends on which ranks are included, and the many tied low-frequency terms in the tail pull on the slope. The following code fits both to a list of texts large enough to give several Heaps' law checkpoints:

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

Applied to the articles of this wiki, at a point when it held 28 articles and 51,444 tokens, the code found 4,985 distinct terms. The ten most frequent were *the*, *and*, *a*, *of*, *in*, *is*, *to*, *that*, *for*, and *it*, all function words. 36 percent of the terms occurred exactly once. The fitted Zipf slope was $-1.18$, close to the ideal $-1$.

Heaps' law fit with $k \approx 3.8$ and $b \approx 0.67$, outside the typical ranges given above. That is what one should expect from a collection this small and this uniform in subject and style. Parameters fitted on a small sample are poor guides to a large collection, which is one reason textbooks quote values from collections such as RCV1.

## References

- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, section 4.2. Addison-Wesley.
- Heaps, H. S. (1978). *Information Retrieval: Computational and Theoretical Aspects*. Academic Press.
- Lewis, D. D. (1997). Reuters-21578 text categorization test collection, distribution 1.0.
- Luhn, H. P. (1958). The automatic creation of literature abstracts. *IBM Journal of Research and Development*, 2(2), 159–165.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 5.1 and 6.2. Cambridge University Press.
- van Leijenhorst, D. C., and van der Weide, T. P. (2005). A formal derivation of Heaps' Law. *Information Sciences*, 170(2–4), 263–272.
- Zipf, G. K. (1949). *Human Behavior and the Principle of Least Effort*. Addison-Wesley.
