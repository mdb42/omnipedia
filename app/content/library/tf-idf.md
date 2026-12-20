---
title: TF-IDF Weighting
summary: How the vector space model weights a term in a document: its count there times the logarithm of how rare it is in the collection. Term frequency, the bag of words and the overlap score on a four-document running example; Spärck Jones's 1972 experiments, where deleting common terms failed and weighting them less worked; inverse document frequency, why it uses document frequency and a logarithm, and its values on Reuters RCV1; the product with term frequency from Salton's group; what IDF can and cannot change in a ranking; the arguments for IDF from information theory and from probability; four worked problems and Python code.
tags: information retrieval, vector space model, TF-IDF, term weighting
parent: vector-space-model
---

The TF-IDF weight of a term in a document is its count times $\log_{10}(N/\mathit{df}_t)$, where $\mathit{df}_t$ of $N$ documents contain the term; it vanishes when $\mathit{df}_t = N$. On a four-document example, TF-IDF lifts an auto-insurance page from third to second for `best car insurance`, but a car review stays first (0.875) and the wanted headline last (0.426). For this unnormalized score, IDF reorders documents only through ratios between query terms' IDFs, never for one-term queries. Spärck Jones (1972) introduced IDF after deleting common terms cut recall; Salton's group multiplied it by term frequency. For rare terms IDF nearly equals the probabilistic weight without relevance information (1.648 against 1.638 for *car*, Reuters RCV1). Limits: counts grow without bound, length is ignored, and IDF's justifications assume independent terms.

A search for car insurance does not care equally about its three words. In the query `best car insurance`, *car* and *insurance* say what the searcher wants, while *best* turns up in documents on every subject and does little to tell one from another. Within a single document, a word used five times is probably more central to it than a word used once. A ranking function has to turn both observations into numbers. The obvious way, counting matches, puts a car review that never mentions insurance above a headline about car insurance rates; TF-IDF weighting is the standard repair.

**TF-IDF weighting** gives each term in each document a weight that grows with the term's count in the document, its **term frequency**, and falls with the number of documents that contain it, through its **inverse document frequency** (IDF). The weights become the coordinates of document vectors in [[vector-space-model|The Vector Space Model]], where [[cosine-similarity|Cosine Similarity]] compares their directions, and the IDF factor survives inside [[okapi-bm25|Okapi BM25]] and among the [[features-for-ranking|features used by learned rankers]].

This page assumes collection frequency and document frequency as [[term-statistics|Term Statistics: Zipf's Law and Heaps' Law]] defines them, and the dictionary of [[inverted-index|The Inverted Index]], which stores each term's document frequency. It is the home of term frequency, the bag-of-words representation, the overlap score, inverse document frequency and the TF-IDF weight, and of the four-document running example that the other articles on the vector space model share. [[search-engine-architecture|The Architecture of a Search Engine]] applies the simplest TF-IDF score to four sentences about the Arctic. The page follows Manning, Raghavan and Schütze (2008, §6.2, pp. 117–120, and §11.3.3, p. 227), with Spärck Jones (1972), Salton, Wong and Yang (1975) and Robertson (2004) for the history and the arguments for IDF. The numbers on the running example and the Reuters statistics are computed by `tools/experiments/vsm/running_example.py`, and the figures by `tools/figures/tf-idf.py`.

## The running example: four documents and the query best car insurance

The articles on the vector space model share one small collection, so that each new idea can be seen changing the same numbers. It has four documents and the query `best car insurance`. Each document is shown by its term counts after [[text-processing-and-indexing|text processing]]: lowercasing, stop-word removal, and folding plurals such as *rates* to *rate*.

- $d_1$, a headline about car insurance rates: *car insurance rates*.
- $d_2$, a car review that repeats *car* and never mentions insurance.
- $d_3$, a page about auto insurance that says *auto* where others say *car*.
- $d_4$, a longer page about car loans and their rates.

The table holds the collection's **term-document count matrix**, with one row per term and one column per document, and the query's counts beside it:

| Term | $d_1$ | $d_2$ | $d_3$ | $d_4$ | query |
|---|---|---|---|---|---|
| auto | 0 | 1 | 3 | 0 | 0 |
| best | 0 | 2 | 1 | 2 | 1 |
| car | 1 | 5 | 0 | 3 | 1 |
| insurance | 1 | 0 | 2 | 0 | 1 |
| loan | 0 | 0 | 0 | 4 | 0 |
| rate | 1 | 0 | 0 | 3 | 0 |

A reader looking for car insurance would want $d_1$ and $d_3$, and would not want $d_2$ or $d_4$. That judgment is the yardstick for every scoring function on this page and on the pages that build on it.

## Term frequency and the overlap score

The **term frequency** $\mathit{tf}_{t,d}$ is the number of times term $t$ occurs in document $d$ (Manning, Raghavan and Schütze, 2008, §6.2, p. 117). Representing a document by the term frequencies of its terms, and nothing else, is the **bag-of-words** model. Word order is discarded, so *Mary is quicker than John* and *John is quicker than Mary* have identical representations (same page).

That loss seems severe, and the model accepts it: every ranking in the vector space model is computed from which words a document contains and how often. Phrases and word order are handled separately, with the positional indexes of [[phrase-queries|Phrase and Proximity Queries]].

The first ranking function that term frequency suggests adds up the counts of the query terms in the document:

$$\text{score}(q, d) = \sum_{t \in q} \mathit{tf}_{t,d}.$$

Manning, Raghavan and Schütze (2008, §6.2.2, p. 119) call it the **overlap score measure**.

**Example (the overlap score).** For `best car insurance`, the overlap score puts the car review $d_2$ first, a document the reader does not want. The score reads the query rows of the count matrix and adds them:

| Document | best + car + insurance | Overlap score |
|---|---|---|
| $d_1$ | 0 + 1 + 1 | 2 |
| $d_2$ | 2 + 5 + 0 | 7 |
| $d_3$ | 1 + 0 + 2 | 3 |
| $d_4$ | 2 + 3 + 0 | 5 |

The ranking is $d_2$, $d_4$, $d_3$, $d_1$: the two documents the reader does not want come first. The overlap score has two flaws, and both show in this ranking.

- **All terms count equally.** A match on a word that appears in nearly every document counts as much as a match on a word that appears in very few, although the rare word says far more about whether the document is on topic. Three of the four documents contain *best*, and its two occurrences in $d_2$ and $d_4$ count as much as two occurrences of *insurance*.
- **Repetition counts without limit.** Five occurrences of *car* in $d_2$ outweigh a document that matches the whole query once.

The first flaw is about the collection, not the document: whether *best* is a weak clue depends on how many other documents contain it. Fixing it needs a measure of how widely each term is spread, and Spärck Jones (1972), who found no systematic study of such a measure before hers, began from a failure.

## Why common terms count for less: Spärck Jones's experiments of 1972

Karen Spärck Jones (1972) measured the first flaw of the overlap score on three test collections indexed by word stems: the Cranfield collection of 200 documents, an INSPEC collection of 541 documents, and a collection of 797 documents on information science described by Keen ("Statistical specificity"). In each, a few terms occurred very widely: in the Cranfield collection one term occurred in 144 of the 200 documents ("Statistical specificity"). Her baseline was "simple term co-ordination", which ranks a document by how many request terms it contains, so that a document sharing three common terms with a request is "retrieved at the same level" as one sharing three rare terms ("Specificity and matching" and "Weighting by specificity"). In this page's terms, it is the overlap score with every count cut to 0 or 1.

**The problem: requests are written in common words.** The terms people used in their requests were far more common than the vocabulary as a whole. In the Cranfield collection the average term of the vocabulary was posted to 9 documents, and the average term used in a request to 31.6; in Keen's collection the figures were 6.1 and 44.8 ("Specificity and matching"). A common term retrieves many documents, and most of them are not relevant.

**The usual remedy: require more terms to match.** Combining terms narrows a search, and Spärck Jones calls it the natural way to deal with frequent terms: in the Cranfield collection, *bound-*, *layer-* and *flow-* occurred in 73, 62 and 144 documents, and only 50 documents contained all three. But she judged relying on term combination "well-known to be risky", and showed from the matching statistics of her collections why it falls short: conjunctions are hard to match. Requests began with 5.3 to 6.9 terms on average, yet the relevant documents that were retrieved matched only 1.8 (Keen) to 3.6 (Cranfield) of them on average (same section).

**The tested remedy: delete the common terms.** Spärck Jones tried removing the very frequent terms; in the INSPEC collection a threshold of 20 documents removed 73 of its 1,341 terms. In all three collections performance fell. The highest recall reached dropped by at least 30 percent, and in Keen's collection from 75 percent to 25 percent, though precision was maintained. The reason was in the requests: about half the terms of a request were very frequent ones, and they were required for the retrieval of many relevant documents. "Throwing very frequent terms away is throwing the baby out with the bath water" (same section).

**What worked: weight every term, common terms less.** Her conclusion was that a match on a frequent term should count for something and a match on a rare term for more, "without disregarding the latter altogether" ("Weighting by specificity"). She weighted a term that occurs in $n$ of $N$ documents by $f(N) - f(n) + 1$, where $f(x)$ is the whole number $m$ with $2^{m-1} < x \le 2^m$, and ranked each document by the sum of the weights of the request terms it contained. On the Cranfield collection a term in 90 documents gets weight 2 and a term in 3 gets weight 7. Weighting improved retrieval on all three collections, and a significance test on the area between the recall-precision curves found the improvement "fully significant" ("Experimental results"). She wrote that "insofar as anything can be called a solid result in information retrieval research, this is one" (same section).

Two features of her weight matter below. The first carries through to IDF: the weight depends on the term's use, not its meaning. Spärck Jones redefined a term's specificity as "the number of documents to which it pertains", so that a frequently used term "functions in retrieval as a nonspecific term, even though its meaning may be quite specific in the ordinary sense" ("Exhaustivity and specificity" and "Statistical specificity"). The second does not: her weight is never zero. On this page's arithmetic, a term in every document gets $f(N) - f(N) + 1 = 1$, so even the Cranfield collection's commonest term keeps weight 1, in line with her refusal to discard common terms. Her weight was used for presence alone: it ignores how often a term occurs within a document (Robertson, 2004, §7).

A note on words: Spärck Jones calls this a weight by **collection frequency**, meaning the number of documents a term occurs in, and contrasts it with weighting by the frequency of a term within a document, which she calls weighting by document frequency ("Weighting by specificity"); both words are used the other way round from today. Today the number of documents is the document frequency, and collection frequency means the total count of occurrences; Robertson (2004, §7.1) points out the older usage. [[history-of-information-retrieval|A History of Information Retrieval]] places these experiments among the other ranking work of the 1960s and 1970s.

## Inverse document frequency

The **document frequency** $\mathit{df}_t$ of a term is the number of documents that contain it. For a collection of $N$ documents, the **inverse document frequency** is

$$\mathit{idf}_t = \log_{10} \frac{N}{\mathit{df}_t}$$

(Manning, Raghavan and Schütze, 2008, §6.2.1, equation 6.7, p. 118). It is Spärck Jones's weight without the steps and without her added 1: Robertson (2004, §2) describes her measure as an integer approximation to $\log_2(N/n)$, and the worked problems below show that her weight is always within 1 of $\log_2(N/n) + 1$. A term in every document has $\mathit{idf} = \log 1 = 0$. A term in one document in a million has $\mathit{idf} = 6$. The logarithm compresses the range, so a term a thousand times rarer gets a weight 3 higher, not a thousand times higher. The base of the logarithm does not affect rankings, since changing it multiplies every weight by the same constant (same page; Robertson, 2004, §§2 and 4); the section on what IDF can change in a ranking below gives the argument.

In the running example, $N = 4$. The document frequencies are read off the count matrix by counting the nonzero entries in each row:

| Term | $\mathit{df}_t$ | $N / \mathit{df}_t$ | $\mathit{idf}_t$ |
|---|---|---|---|
| auto | 2 | 4/2 | 0.301 |
| best | 3 | 4/3 | 0.125 |
| car | 3 | 4/3 | 0.125 |
| insurance | 2 | 4/2 | 0.301 |
| loan | 1 | 4/1 | 0.602 |
| rate | 2 | 4/2 | 0.301 |

*Insurance* occurs in half the documents and *car* in three-quarters, so *insurance* gets the larger weight, 0.301 against 0.125. With only four documents the possible values are coarse, 0, 0.125, 0.301 and 0.602, but the order is what matters.

### Document frequency, not collection frequency

IDF is computed from the number of documents that contain a term, not from the total number of its occurrences, its **collection frequency**. Manning, Raghavan and Schütze (2008, §6.2.1, p. 118) first raise the obvious idea, to scale a term's weight down by a factor that grows with its collection frequency, and set it aside: to discriminate between documents for scoring, a document-level statistic serves better than a collection-wide one. Their example, from the Reuters collection, is *try* and *insurance*: almost the same collection frequency, 10,422 and 10,440 occurrences, but *try* occurs in 8,760 documents and *insurance* in 3,997 (Figure 6.7, p. 118). [[term-statistics|Term Statistics: Zipf's Law and Heaps' Law]] explains the difference: *insurance* repeats within the documents about it, and *try* is spread thinly. Only document frequency registers that *insurance* is the better clue.

The running example shows the same thing on a small scale. *Auto* and *loan* each occur 4 times in all. But *loan* is confined to one document and *auto* is spread over two, so *loan* gets the higher IDF, 0.602 against 0.301.

### IDF on Reuters RCV1

Manning, Raghavan and Schütze (2008, §6.2.1, Figure 6.8, p. 119) give document frequencies and IDFs, with logarithms to base 10, for four terms in the Reuters collection of $N = 806{,}791$ documents (RCV1):

| Term | $\mathit{df}_t$ | $\mathit{idf}_t$ |
|---|---|---|
| auto | 6,723 | 2.08 |
| car | 18,165 | 1.65 |
| insurance | 19,241 | 1.62 |
| best | 25,235 | 1.50 |

The differences are modest because all four terms are moderately common. For a term such as *the*, present in nearly every document, the weight would be close to zero, and for a term in a single document it would be about 5.91, several times larger. (The textbook's two tables disagree about *insurance*: this one gives it a document frequency of 19,241, and Figure 6.7, the comparison with *try*, gives 3,997. Both are labeled as Reuters data, and the text does not explain the difference, so the two tables should not be combined.)

### The shape of the IDF curve

{{figure: idf-curve.svg | IDF against document frequency for a collection the size of Reuters RCV1. On a linear axis (left), notice that the weight falls steeply over the first few thousand documents and is nearly flat after that, so most of its range separates rare terms from one another. On a logarithmic axis (right) the same function is a straight line: every tenfold drop in document frequency adds 1 to the weight, or about 3.3 bits on the right-hand scale. The four Reuters terms of the table sit close together near the middle.}}

On a linear axis, IDF falls steeply over the first few thousand documents and is nearly flat after that. Without the logarithm, $N/\mathit{df}_t$ would give a term in one document 806,791 times the weight of a term in every document, and one rare word in a query would swamp everything else. With it, the largest possible weight in RCV1 is $\log_{10} 806{,}791 \approx 5.91$.

On a logarithmic axis, IDF is a straight line of slope $-1$: $\mathit{idf}_t = \log N - \log \mathit{df}_t$. A term's weight depends only on how many powers of ten separate its document frequency from the collection size.

The logarithm has a reason beyond compression. Robertson (2004, §4) points out that if terms occurred in documents independently, the logarithm of an inverse probability would be exactly the quantity that adds across terms, and that this "suggests strongly" a logarithm rather than a linear function of $N/\mathit{df}_t$, which would fit the intuition equally well. The section on why IDF works below follows the argument through.

## The TF-IDF weight

Inverse document frequency measures a term across the collection, and term frequency measures it within one document. The **TF-IDF weight** of term $t$ in document $d$ is their product,

$$\text{tf-idf}_{t,d} = \mathit{tf}_{t,d} \times \mathit{idf}_t$$

(Manning, Raghavan and Schütze, 2008, §6.2.2, equation 6.8, p. 119). In words: a term's weight in a document is how often it occurs there, scaled by how rare it is in the collection. It is highest when a term occurs many times in a few documents, lower when the term occurs fewer times or in more documents, and zero when the term occurs in every document. Replacing the raw counts of the overlap score with these weights gives the TF-IDF score

$$\text{score}(q, d) = \sum_{t \in q} \text{tf-idf}_{t,d}$$

(same page).

### Where the product came from

Spärck Jones's weight counted presence only. The count within a document had a longer history as evidence. Luhn proposed that the more often a notion occurs in a document, the more importance its author attaches to it (Luhn, 1957, p. 315), and that "the frequency of word occurrence in an article furnishes a useful measurement of word significance" (Luhn, 1958, p. 160). As a weight in retrieval experiments it was already in use when Spärck Jones wrote: she cites Salton (1968) as using a term's frequency of occurrence in a document as its weight, and his experiments as showing a noticeable improvement over unweighted terms (Spärck Jones, 1972, "Weighting by specificity"). Gerard Salton's group at Cornell joined the two. Robertson (2019, "1970s and 80s") writes that her weighting "was taken up quickly by Salton's group", and Robertson (2004, §7) that TF-IDF measures "emerged from extensive empirical studies of combinations of weighting factors, particularly by the Cornell group". Salton, Wong and Yang (1975, p. 615) describe multiplying the term frequency $f_{ik}$ of term $k$ in document $i$ by an IDF in Spärck Jones's stepped form as one of the best automatic weighting procedures in an earlier study by Salton and Yang. In that study, on a collection of 424 documents in aerodynamics, it improved average precision at ten recall levels by about 14 percent over term frequency alone (p. 616, Table I), and the reverse weighting, term frequency multiplied by a factor that grows with document frequency, lowered performance by about ten percent (pp. 616–617).

The combination was found by experiment. Robertson (2004, §7) notes that neither Spärck Jones's proposal nor the probabilistic relevance weighting of the 1970s used within-document frequency, so an argument for IDF is not yet an argument for multiplying it by term frequency; the section on why IDF works below takes up both.

### The running example weighted

Multiplying each row of the count matrix by its term's IDF gives the TF-IDF matrix. Values are rounded to three decimals and computed from unrounded IDFs:

| Term | $d_1$ | $d_2$ | $d_3$ | $d_4$ |
|---|---|---|---|---|
| auto | 0 | 0.301 | 0.903 | 0 |
| best | 0 | 0.250 | 0.125 | 0.250 |
| car | 0.125 | 0.625 | 0 | 0.375 |
| insurance | 0.301 | 0 | 0.602 | 0 |
| loan | 0 | 0 | 0 | 2.408 |
| rate | 0.301 | 0 | 0 | 0.903 |

The score of each document adds its weights for the three query terms:

| Document | best + car + insurance | TF-IDF score |
|---|---|---|
| $d_1$ | 0 + 0.125 + 0.301 | 0.426 |
| $d_2$ | 0.250 + 0.625 + 0 | 0.875 |
| $d_3$ | 0.125 + 0 + 0.602 | 0.727 |
| $d_4$ | 0.250 + 0.375 + 0 | 0.625 |

{{figure: running-scores.svg | The running example scored for best car insurance, by the overlap score (left) and the TF-IDF score (right). Solid bars are the documents a reader would want, about car or auto insurance; hatched bars are the car review and the car-loan page. Notice that IDF lifts the auto-insurance page from third to second, because insurance is the rarer query term, but the car review stays first on the strength of five occurrences of car.}}

IDF has done part of the job. *Insurance*, the rarer query term, now counts for 2.41 times as much per occurrence as *best* or *car*, and the auto-insurance page $d_3$ rises from third to second, ahead of the car-loan page $d_4$. Two problems remain:

- **$d_2$ is still first.** Five occurrences of *car* at 0.125 each, with two of *best*, outweigh anything $d_1$ can offer.
- **$d_1$ is last.** It matches two of the three query terms and is exactly what the reader wants, but it is short and every count in it is 1.

The two remaining problems are the second flaw of the overlap score and a new one, length. [[tf-idf-variants|Variants of TF-IDF Weighting]] replaces the raw count with a sublinear one, so that repetition earns less and less. [[cosine-similarity|Cosine Similarity]] divides by the length of the document vector, so that a long document cannot collect a large score by its length alone. With both, $d_1$ ranks first and $d_3$ second.

### Repetition on Reuters statistics

The running example's counts are small. With counts of a realistic size, the repetition problem is starker. Take three made-up documents and score them for the query `car insurance`, with the Reuters IDFs above as printed to two decimals (*car* 1.65, *insurance* 1.62):

| Document | car | insurance | TF-IDF score |
|---|---|---|---|
| A | 100 | 0 | 165.00 |
| B | 1 | 1 | 3.27 |
| C | 10 | 2 | 19.74 |

A never mentions insurance, yet it outscores C, which uses both query terms, by more than eight times. Raw term frequency lets one heavily repeated term carry a document a long way. [[tf-idf-variants|Variants of TF-IDF Weighting]] returns to these three documents with sublinear term frequency. Longer documents also tend to have larger term frequencies (Manning, Raghavan and Schütze, 2008, §6.4.4, p. 129), which is what the length normalization of [[cosine-similarity|Cosine Similarity]] corrects.

### What IDF can change in a ranking

For the unnormalized TF-IDF score defined here, IDF reorders documents only through the ratios between the IDFs of the query terms. Multiplying every IDF by the same positive constant multiplies every score by that constant and leaves the order alone; the base of the logarithm is one such constant. What IDF changes is how much each query term counts relative to the others.

**Example (a one-term query).** IDF does not change how the one-term query `car` ranks the running example. For a query of one term, every document's score is its count of that term times the same IDF value, so the order is the order of the counts as long as that value is positive. (A term in every document has IDF 0, and then every score is 0.) The query `car` scores the documents 0.125, 0.625, 0 and 0.375. That is 0.125 times their counts of *car*, 1, 5, 0 and 3, and it ranks them exactly as the counts do.

In `best car insurance`, the ratio of 2.41 between the IDFs of *insurance* and *car* is what moves $d_3$ above $d_4$. *Best* and *car* share one IDF, call it $c$, and *insurance* has $rc$, so $d_3$ scores $c(1 + 2r)$ and $d_4$ scores $5c$: $d_3$ is ahead exactly when $r > 2$. The ratio is a property of the whole collection, so a change anywhere in the collection can change it, and with it the order of documents that did not change; the third worked problem shows an added document reversing the scores of two documents with other counts, scored with the collection's IDFs.

Length normalization breaks this property. Under [[cosine-similarity|Cosine Similarity]], a document's score is divided by the length of its vector, and that length depends on the IDFs of all the document's terms, query terms or not, so IDF can reorder documents even for a one-term query. With TF-IDF weights and cosine normalization (ntc), the query `best` ranks the documents $d_2$, $d_3$, $d_4$, $d_1$, by their normalized weights for *best*, 0.339, 0.114, 0.096 and 0. Raw counts put $d_4$ (2) above $d_3$ (1), and cosine-normalized raw counts (nnc) rank $d_2$, $d_4$, $d_3$, $d_1$ (0.365, 0.324, 0.267, 0). $d_4$ has twice $d_3$'s count of *best* either way; what IDF changes is the lengths. With TF-IDF weights $d_4$'s vector is 2.39 times as long as $d_3$'s (2.611 against 1.093), with raw counts 1.65 times (6.164 against 3.742), mostly because *loan*, which $d_4$ contains four times and the query not at all, has the collection's highest IDF.

## Four misreadings of TF-IDF

**Example (a term's weight is not a property of the document).** A term has one IDF, shared by every document, and a TF-IDF weight in every document. Adding a document to the collection can change the IDF, and so the weights, of terms in documents that were not touched. Spärck Jones (1972, "Experimental results") counted this in favor of her weight, which "is naturally adjusted to follow the growth of and changes in a collection"; the third worked problem shows what it costs a system that stores weights.

**Example (IDF is not a stop list).** A term in every document gets weight zero, which acts like removing it, the comparison Manning, Raghavan and Schütze (2008, §6.2.2, Exercise 6.9, p. 119) invite. But a common term that misses a few documents keeps a small positive weight: in the running example *best* is in three of the four documents and still counts 0.125 per occurrence. [[stop-words|Stop Words]] measures what removing common words saves and costs.

**Example (the query side and the document side are separate choices).** The score above weights documents by TF-IDF and counts each query term once. Other schemes put IDF only on the query side, or on both; the standard scheme lnc.ltc keeps IDF out of the document vectors "for both effectiveness and efficiency reasons" (Manning, Raghavan and Schütze, 2008, §6.4.3, p. 128). [[tf-idf-variants|Variants of TF-IDF Weighting]] names these choices.

**Example ("TF-IDF" names a family, and its members rank differently).** Libraries differ in the base of the logarithm, in smoothing and in normalization. scikit-learn 1.5.2's `TfidfTransformer` uses the natural logarithm, by default the smoothed IDF $\ln \frac{1 + N}{1 + \mathit{df}_t} + 1$, and divides each document vector by its Euclidean length; its documentation explains the added 1 as keeping terms in every document from being "entirely ignored". On the running example the changes are not cosmetic. With the added 1 and no smoothing or normalization, the IDFs of *insurance* and *car* become 1.693 and 1.288, a ratio of 1.31 instead of 2.41, and the ranking for `best car insurance` returns to the overlap score's order, $d_2$, $d_4$, $d_3$, $d_1$. The code is under "In Python" below.

## Why IDF works: three arguments and their assumptions

IDF began as a heuristic. Robertson (2004, §1) describes it as "an heuristic implementation" of Spärck Jones's intuition, and reviews the later attempts to explain why it works. Three lines of argument recur, and each rests on its own assumption.

### Discrimination: the original intuition

The intuition was that "a query term which occurs in many documents is not a good discriminator, and should be given less weight than one which occurs in few documents" (Robertson, 2004, §1). A term in nearly every document divides the collection into one large group and a few exceptions, which does little to separate the documents a searcher wants from the rest. The argument assumes that the documents a searcher wants are few, so that a term spread over most of the collection cannot single them out.

Salton, Wong and Yang (1975, pp. 618–619) measured discrimination in another sense and reached a different ranking of terms. They defined a term's **discrimination value** as the change in the density of the document space when the term is removed: a good discriminator is one whose presence makes documents less alike. On a collection of 450 medical documents with 4,726 terms, the terms in one document had an average rank in discrimination value above 3,000, the terms in more than 25 documents ranks above 4,000, and the best discriminators were terms whose document frequency was "neither too low nor too high" (Figure 6, p. 619). IDF gives the highest weight to exactly the terms in one document. On this page's reading, the two measures answer different questions. IDF weighs a match between a query term and a document, while discrimination value asks how much a term spreads the whole collection apart, and a term in one document changes only that document's vector. Salton, Wong and Yang used discrimination value to choose index terms, not to weight query matches.

### The information-theoretic reading, worked

If a term occurs in a fraction $\mathit{df}_t / N$ of documents, then $\log(N/\mathit{df}_t)$ is $-\log$ of the probability that a random document contains the term, the quantity information theory calls the information in that event (Robertson, 2004, §§4–5; he notes in §5 that reading $-\log p$ as the information in a single message is an interpretation Shannon did not make). Pick a document at random from Reuters RCV1. The probability that it contains *car* is $18{,}165 / 806{,}791 \approx 0.0225$. Shannon's measure of the surprise, $-\log_2 0.0225$, is 5.47 bits. That is the IDF of *car* measured in bits instead of powers of ten: $1.648 \times \log_2 10 \approx 5.47$. The right-hand axis of the IDF figure gives every term's weight in these units.

The reading also explains why IDFs are added. Suppose occurrences of different terms were independent. Then the probability that a random document contains both *car* and *insurance* would be the product $0.0225 \times 0.0238 \approx 0.000537$. The information in that joint event would be the sum $1.648 + 1.623 = 3.270$ in base 10, since the logarithm turns the product into a sum (Robertson, 2004, §4, makes the same argument). Summing IDFs over the matched query terms therefore ranks a document by how improbable its pattern of matches would be by chance.

The reading assumes independence, which Robertson (2004, §4) grants is not really believed; *car* and *insurance*, which form a common phrase, are unlikely to occur independently. He finds it problematic for two further reasons (§5). It is hard to fix one space of events in which the probabilities of all the terms are defined. And it says nothing about the query: on a Shannon view every term in a document carries information, so there is no reason to count the query terms and ignore the rest (§5.2). He concludes that a strong justification of IDF from information theory "seems unlikely".

### The probabilistic reading: IDF without relevance information

The [[binary-independence-model|Binary Independence Model]] derives a term weight from the probabilities that a term appears in relevant and in nonrelevant documents. Suppose nothing is known about which documents are relevant. Take the probability for a relevant document as a constant, as Croft and Harper (1979) proposed, set it to 1/2 (Manning, Raghavan and Schütze, 2008, §11.3.3, p. 227), and estimate the probability for a nonrelevant one as $\mathit{df}_t/N$, since almost every document in a collection is nonrelevant. The weight becomes $\log \frac{N - \mathit{df}_t}{\mathit{df}_t}$, which is close to $\log(N/\mathit{df}_t)$ when the term is rare (Manning, Raghavan and Schütze, 2008, §11.3.3, equation 11.22, p. 227; Robertson, 2004, §6.4). The two weights differ by

$$\log \frac{N}{\mathit{df}_t} - \log \frac{N - \mathit{df}_t}{\mathit{df}_t} = \log \frac{N}{N - \mathit{df}_t} = -\log\!\left(1 - \frac{\mathit{df}_t}{N}\right),$$

which is close to zero when $\mathit{df}_t$ is a small fraction of $N$. For *car* in Reuters the fraction is 0.0225, and the two weights are 1.638 and 1.648.

Robertson (2004, §6.5) calls this "a strong justification for IDF", "considerably stronger than any of the information-theory justifications", because it rests on an explicit model of relevance with stated simplifying assumptions. Its assumption about terms is not quite the same as independence across the whole collection: terms are taken to be independent within the relevant documents and within the nonrelevant ones, which Robertson (2004, §6.1) judges "just slightly more realistic".

The two weights part company for common terms. A term in half the documents gets IDF $\log 2 \approx 0.301$, but probabilistic weight $\log 1 = 0$. A term in more than half gets a negative probabilistic weight, an odd prediction for a query term. Robertson (2004, §6.4) reports that Robertson and Walker (1997) traced this to the fixed probability of 1/2 and, by letting that probability rise with document frequency, recovered a weight of the form $C + \log(N/\mathit{df}_t)$, with a constant $C$, which avoids the anomaly. SMART's "probabilistic IDF" instead clips the weight at zero, $\max\{0, \log \frac{N - \mathit{df}_t}{\mathit{df}_t}\}$ (Manning, Raghavan and Schütze, 2008, Figure 6.15, p. 128), an option of [[tf-idf-variants|Variants of TF-IDF Weighting]].

### Why multiply by term frequency

The same independence argument can be stretched to term frequency: if each further occurrence of a term in a document were independent of the earlier ones, each would add another IDF, and the total would be $\mathit{tf}_{t,d} \times \mathit{idf}_t$ (Robertson, 2004, §7.1). Robertson finds the stretch unsound: counting occurrences moves from a space of documents to a space of word positions, where $\mathit{df}_t/N$ is no longer the probability in question, a problem that "seems to be fatal" (same section).

His justification of the product goes through [[okapi-bm25|Okapi BM25]]. BM25 is a term frequency factor times the probabilistic weight, which reduces to an IDF without relevance information, so it has the form of TF-IDF. Its term frequency factor is strongly nonlinear and sets a ceiling on what one term can contribute to a score (Robertson, 2004, §8.3), the remedy for the car review's five occurrences of *car*. A further line of argument does not derive the weight at all: it states conditions that any reasonable weight should meet and tests formulas against them, in [[term-weighting-constraints|Constraints on Term Weighting]]. The components also survive as inputs to learned rankers: [[features-for-ranking|Features for Ranking]] tabulates the LETOR 3.0 features, which include the summed term frequency, the summed IDF and the summed TF-IDF of the query terms as three separate features.

## Terms used on this page

- **Term frequency** $\mathit{tf}_{t,d}$: the number of times term $t$ occurs in document $d$.
- **Bag of words**: a representation of a document by its term frequencies alone, without word order.
- **Overlap score**: the sum over the query terms of their term frequencies in a document.
- **Document frequency** $\mathit{df}_t$: the number of documents that contain term $t$. Spärck Jones (1972) calls this a term's collection frequency.
- **Collection frequency**: the total number of occurrences of a term in the collection.
- **Inverse document frequency** $\mathit{idf}_t$: $\log_{10}(N/\mathit{df}_t)$ for a collection of $N$ documents.
- **TF-IDF weight**: $\mathit{tf}_{t,d} \times \mathit{idf}_t$; the **TF-IDF score** of a document for a query is the sum of the TF-IDF weights of the query terms.
- **Term-document count matrix**: the table of term frequencies, one row per term and one column per document.
- **Specificity** (in Spärck Jones's statistical sense): the number of documents to which a term pertains.
- **Discrimination value** (Salton, Wong and Yang, 1975): the change in the density of the document space when a term is removed.

## Worked problems

The first problem is adapted from Manning, Raghavan and Schütze (2008), Exercise 6.10, with new term frequencies. The second and third are posed on the running example, and the fourth on Spärck Jones's (1972) Cranfield figures. The numbers of the second and third are computed by `tools/experiments/vsm/running_example.py`.

**Problem 1 (adapted from Manning, Raghavan and Schütze, 2008, Exercise 6.10).** Three documents have the term frequencies below. Using the Reuters IDF values of the table above as printed (*car* 1.65, *auto* 2.08, *insurance* 1.62, *best* 1.5), compute the TF-IDF weight of each term in each document, and rank the documents for the query `car insurance` by the TF-IDF score.

| Term | Doc1 | Doc2 | Doc3 |
|---|---|---|---|
| car | 30 | 2 | 8 |
| auto | 0 | 12 | 1 |
| insurance | 0 | 12 | 9 |
| best | 9 | 0 | 4 |

*Solution.* Doc1 ranks first with 49.50, although it never mentions insurance; Doc3 follows with 27.78 and Doc2 with 22.74. Each weight is the count times the term's IDF, $\text{tf-idf}_{t,d} = \mathit{tf}_{t,d} \times \mathit{idf}_t$:

| Term | IDF | Doc1 | Doc2 | Doc3 |
|---|---|---|---|---|
| car | 1.65 | 30 × 1.65 = 49.50 | 2 × 1.65 = 3.30 | 8 × 1.65 = 13.20 |
| auto | 2.08 | 0 | 12 × 2.08 = 24.96 | 1 × 2.08 = 2.08 |
| insurance | 1.62 | 0 | 12 × 1.62 = 19.44 | 9 × 1.62 = 14.58 |
| best | 1.5 | 9 × 1.5 = 13.50 | 0 | 4 × 1.5 = 6.00 |

The counts of *auto* and *insurance* in Doc2 are equal, 12 each, but *auto* is the rarer term in Reuters, so its weight is larger, 24.96 against 19.44. For `car insurance` the score adds the two query rows: 49.50 for Doc1, $3.30 + 19.44 = 22.74$ for Doc2 and $13.20 + 14.58 = 27.78$ for Doc3. The IDFs of *car* and *insurance* are nearly equal, so IDF cannot change much here, and Doc1's thirty occurrences of one query term outweigh Doc3's use of both. This is the repetition problem again; sublinear term frequency, in [[tf-idf-variants|Variants of TF-IDF Weighting]], is the remedy.

**Problem 2 (another query).** Rank the four documents of the running example for the query `auto insurance`, by the overlap score and by the TF-IDF score.

*Solution.* Both scores rank $d_3$ first, $d_1$ and $d_2$ tied behind it, and $d_4$ last with a score of zero. The counts of *auto* are 0, 1, 3, 0 and of *insurance* 1, 0, 2, 0, and both terms have IDF 0.301:

| Document | auto + insurance | Overlap score | TF-IDF score |
|---|---|---|---|
| $d_1$ | 0 + 1 | 1 | 0 + 0.301 = 0.301 |
| $d_2$ | 1 + 0 | 1 | 0.301 + 0 = 0.301 |
| $d_3$ | 3 + 2 | 5 | 0.903 + 0.602 = 1.505 |
| $d_4$ | 0 + 0 | 0 | 0 |

Because the two query terms have the same IDF, every TF-IDF score is 0.301 times the overlap score, and the two rankings must agree. IDF changes an order only through differences between the query terms' IDF values, and here there are none. The auto-insurance page is first, as a reader would want. The headline $d_1$, which is about car insurance, ties with the car review, because each contains exactly one of the two words once.

**Problem 3 (a document is added).** A fifth document, $d_5$, with *car* twice and *insurance* and *best* once each, joins the running example. Recompute the IDF of every term and the TF-IDF scores for `best car insurance`.

*Solution.* Every IDF changes, and the scores of the four old documents change with them although their text did not. Now $N = 5$, and $d_5$ raises the document frequencies of *best*, *car* and *insurance* by one:

| Term | $\mathit{df}_t$ before | $\mathit{idf}_t$ before | $\mathit{df}_t$ after | $\mathit{idf}_t$ after |
|---|---|---|---|---|
| auto | 2 | $\log_{10}(4/2) = 0.301$ | 2 | $\log_{10}(5/2) = 0.398$ |
| best | 3 | 0.125 | 4 | $\log_{10}(5/4) = 0.097$ |
| car | 3 | 0.125 | 4 | 0.097 |
| insurance | 2 | 0.301 | 3 | $\log_{10}(5/3) = 0.222$ |
| loan | 1 | 0.602 | 1 | $\log_{10}(5/1) = 0.699$ |
| rate | 2 | 0.301 | 2 | 0.398 |

The terms $d_5$ does not contain became rarer relative to the collection, so their IDF rose. The terms it contains became more common, and theirs fell. The scores, from unrounded IDFs:

| Document | best + car + insurance | Score before | Score after |
|---|---|---|---|
| $d_1$ | 0 + 1 × 0.097 + 1 × 0.222 | 0.426 | 0.319 |
| $d_2$ | 2 × 0.097 + 5 × 0.097 + 0 | 0.875 | 0.678 |
| $d_3$ | 1 × 0.097 + 0 + 2 × 0.222 | 0.727 | 0.541 |
| $d_4$ | 2 × 0.097 + 3 × 0.097 + 0 | 0.625 | 0.485 |
| $d_5$ | 1 × 0.097 + 2 × 0.097 + 1 × 0.222 | | 0.513 |

The ranking is $d_2$, $d_3$, $d_5$, $d_4$, $d_1$. The four old documents keep their order here, but an added document can reverse the scores of two documents with other counts, scored with the collection's IDFs. The ratio of the IDF of *insurance* to that of *car* moved from $0.301/0.125 = 2.41$ to $0.222/0.097 = 2.29$. A document with *car* seven times and one with *insurance* three times would score $7 \times 0.125 = 0.875$ and $3 \times 0.301 = 0.903$ before the addition, and $7 \times 0.097 = 0.678$ and $3 \times 0.222 = 0.666$ after it, so the pair changes places. (Two such documents are not in the collection; if they were, their own counts would change the document frequencies too.) A system that stores TF-IDF weights must therefore either recompute them as the collection changes or keep IDF out of the stored document weights, as the lnc.ltc scheme does (Manning, Raghavan and Schütze, 2008, §6.4.3, p. 128; [[tf-idf-variants|Variants of TF-IDF Weighting]]).

**Problem 4 (Spärck Jones's stepped weight).** Spärck Jones (1972, "Weighting by specificity") weights a term in $n$ of $N$ documents by $f(N) - f(n) + 1$, where $f(x)$ is the whole number $m$ with $2^{m-1} < x \le 2^m$. Show that the weight is always within 1 of $\log_2(N/n) + 1$ and never increases as $n$ grows. Then, on her Cranfield collection of $N = 200$ documents, compare two documents she describes: one matching a request on two terms that occur in 15 and 43 documents, the other on two terms that occur in 3 and 7.

*Solution.* The weight is within 1 of $\log_2(N/n) + 1$, never rises with $n$, and ranks the second document above the first, 13 to 8, as IDF does. The condition $2^{m-1} < x \le 2^m$ says that $m - 1 < \log_2 x \le m$, so $f(x) = \lceil \log_2 x \rceil$, the smallest whole number not below $\log_2 x$. For any real $a$, $a \le \lceil a \rceil < a + 1$. Apply this to $a = \log_2 N$ and $b = \log_2 n$ and subtract: $\lceil a \rceil - \lceil b \rceil$ is greater than $(a) - (b + 1)$ and less than $(a + 1) - b$, so it lies strictly within 1 of $a - b = \log_2(N/n)$. Adding 1 to both gives the bound. The ceiling never decreases as its argument grows, so $f(n)$ never decreases as $n$ grows, and the weight never increases.

For $N = 200$, $f(200) = 8$, since $128 < 200 \le 256$. The weights and their smooth counterparts are:

| $n$ | $f(n)$ | Weight $9 - f(n)$ | $\log_2(200/n) + 1$ | $\log_{10}(200/n)$ |
|---|---|---|---|---|
| 3 | 2 | 7 | 7.059 | 1.824 |
| 7 | 3 | 6 | 5.837 | 1.456 |
| 15 | 4 | 5 | 4.737 | 1.125 |
| 43 | 6 | 3 | 3.218 | 0.668 |
| 90 | 7 | 2 | 2.152 | 0.347 |
| 200 | 8 | 1 | 1.000 | 0 |

The document matching on terms in 15 and 43 documents is retrieved at level $5 + 3 = 8$, and the one matching on terms in 3 and 7 at level $7 + 6 = 13$, the values Spärck Jones gives (same section). Base-10 IDF orders them the same way, $1.125 + 0.668 = 1.793$ against $1.824 + 1.456 = 3.280$. Over every $n$ from 1 to 200, the largest gap between the stepped weight and $\log_2(200/n) + 1$ is 0.633. The last row shows the one structural difference: a term in every document keeps weight 1 under her formula and gets 0 from IDF.

## A weight relative to the collection and the query

A TF-IDF weight multiplies two kinds of evidence: how often a term occurs in a document, and how few documents of the collection contain it. The second is the newer idea, and it has a property the first lacks. A term's IDF is not a fact about the term: *car* weighs 0.125 among four documents and 0.097 among five, and Spärck Jones's commonest Cranfield term is weak evidence because of how the collection uses it, not because of what it means. Nor does IDF act on its own: in the unnormalized TF-IDF score it reorders documents only through the ratios between the IDFs of the query's terms, so a one-term query ranks as raw counts do, and an added document can reverse the scores of two documents whose counts it never touched. Once lengths are normalized, a document's other terms enter too, and IDF reorders even a one-term query. A term's value as evidence depends on the collection it is counted in and on the other terms of the query beside it. That is why a system that stores such weights must recompute them, or keep IDF on the query side, as its collection grows, and why two libraries with different IDF formulas can rank the same documents differently.

TF-IDF leaves the other kind of evidence raw. On the running example the car review still wins on five occurrences of *car*, and the short headline, the best match, still comes last. [[cosine-similarity|Cosine Similarity]] treats documents as vectors of these weights and compares their directions, which removes the advantage of length and puts the headline first. [[tf-idf-variants|Variants of TF-IDF Weighting]] dampens repeated counts, names the choices of term frequency, IDF and normalization with the SMART notation, and adds pivoted length normalization. [[binary-independence-model|Binary Independence Model]] derives the probabilistic weight that IDF approximates, and [[okapi-bm25|Okapi BM25]] combines it with a term frequency factor that saturates.

## In Python

The TF-IDF score of the running example, in plain Python with base-10 logarithms, reproduces the scores 0.426, 0.875, 0.727 and 0.625:

```python
import math

docs = {
    'd1': {'car': 1, 'insurance': 1, 'rate': 1},
    'd2': {'auto': 1, 'best': 2, 'car': 5},
    'd3': {'auto': 3, 'best': 1, 'insurance': 2},
    'd4': {'best': 2, 'car': 3, 'loan': 4, 'rate': 3},
}
N = len(docs)
df = {}
for counts in docs.values():
    for t in counts:
        df[t] = df.get(t, 0) + 1
idf = {t: math.log10(N / n) for t, n in df.items()}

def score(query, counts):
    return sum(counts.get(t, 0) * idf.get(t, 0.0) for t in query)

query = ['best', 'car', 'insurance']
for d, counts in docs.items():
    print(d, round(score(query, counts), 3))
```

scikit-learn's `TfidfTransformer` computes a different member of the family. With scikit-learn 1.5.2 and its defaults (natural logarithm, smoothed IDF plus 1, Euclidean normalization), the same score ranks the documents $d_2$, $d_1$, $d_3$, $d_4$ (1.267, 1.110, 0.760, 0.615). With smoothing and normalization turned off, the IDF is $\ln(N/\mathit{df}_t) + 1$ and the ranking is the overlap score's, $d_2$, $d_4$, $d_3$, $d_1$ (9.014, 6.438, 4.674, 2.981):

```python
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfTransformer

rows = list(docs.values())
vec = DictVectorizer()
counts = vec.fit_transform(rows)
names = list(vec.get_feature_names_out())
q = [names.index(t) for t in query]
for opts in ({}, {'smooth_idf': False, 'norm': None}):
    tfidf = TfidfTransformer(**opts).fit(counts)
    w = tfidf.transform(counts).toarray()
    print(opts, dict(zip(names, tfidf.idf_.round(3).tolist())))
    print('  scores', [round(float(row[q].sum()), 3) for row in w])
```

## References

- Croft, W. B., and Harper, D. J. (1979). Using probabilistic models of information retrieval without relevance information. *Journal of Documentation*, 35, 285–295. Cited from Manning, Raghavan and Schütze (2008, §11.3.3) and Robertson (2004, §6.4).
- Luhn, H. P. (1957). A statistical approach to mechanized encoding and searching of literary information. *IBM Journal of Research and Development*, 1(4), 309–317.
- Luhn, H. P. (1958). The automatic creation of literature abstracts. *IBM Journal of Research and Development*, 2(2), 159–165.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §6.2 (pp. 117–120, Figures 6.7–6.9, Exercises 6.9 and 6.10), §6.4.3–6.4.4 (Figure 6.15, pp. 128–129) and §11.3.3 (p. 227). Cambridge University Press. Online edition (2009); page, figure and exercise numbers follow it.
- Robertson, S. (2004). Understanding inverse document frequency: On theoretical arguments for IDF. *Journal of Documentation*, 60(5), 503–520. Author's version; locations are its section numbers.
- Robertson, S. (2019). A brief history of search results ranking. *IEEE Annals of the History of Computing*, 41(2), 22–28. Author's version; locations are its section names.
- Robertson, S. E., and Walker, S. (1997). On relevance weights with little relevance information. In *Proceedings of SIGIR 1997*, 16–24. Cited from Robertson (2004, §6.4).
- Salton, G. (1968). *Automatic Information Organization and Retrieval*. McGraw-Hill. Cited from Spärck Jones (1972).
- Salton, G., Wong, A., and Yang, C. S. (1975). A vector space model for automatic indexing. *Communications of the ACM*, 18(11), 613–620.
- Salton, G., and Yang, C. S. (1973). On the specification of term values in automatic indexing. *Journal of Documentation*, 29, 351–372. Cited from Salton, Wong and Yang (1975) and Robertson (2004, §7).
- scikit-learn developers. `sklearn.feature_extraction.text.TfidfTransformer`, class documentation, scikit-learn 1.5.2.
- Spärck Jones, K. (1972). A statistical interpretation of term specificity and its application in retrieval. *Journal of Documentation*, 28(1), 11–21. 2004 reprint, *Journal of Documentation*, 60(5), 493–502; locations are the paper's section names.
