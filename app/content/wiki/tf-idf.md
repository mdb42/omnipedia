---
title: TF-IDF Weighting
summary: The standard way to weight terms in the vector space model. Term frequency and the bag-of-words view, document frequency and inverse document frequency, their product as a term weight, a four-document running example worked by hand, a worked example on Reuters statistics, and the theoretical arguments for IDF.
tags: information retrieval, vector space model, TF-IDF, term weighting
topic: vector-space-model
---

For the query `best car insurance`, the three words do not matter equally. *Car* and *insurance* say what the searcher wants. *Best* appears in so many documents, on every subject, that it does less to tell one document from another. Within a single document, a word that appears ten times is probably more central than one that appears once. How should a ranking function turn these two observations into numbers?

The standard answer is **TF-IDF** weighting. It gives each term in each document a weight that grows with the term's count in the document, its **term frequency**, and shrinks with the number of documents that contain it, through its **inverse document frequency**. The two components underlie most of the ranking functions in this course. Later articles in this topic build on the definitions here: [[cosine-similarity|cosine similarity]] uses the weights as the coordinates of document vectors, and [[tf-idf-variants|variants of TF-IDF]] refines how each component is computed.

Here is the route, following Manning, Raghavan, and Schütze (2008, §6.2). First we set up a four-document collection that the rest of this topic shares. Then we score it by term frequency alone and see why that fails. Next we add inverse document frequency and multiply the two. Finally we ask why IDF works, from information theory and from probability. The [[search-engine-architecture|architecture article]] previewed the simplest TF-IDF score on the thesis student's Arctic sentences; this article develops it properly.

## A running example

The articles in this topic share one small collection, so that each new idea can be seen changing the same numbers. It has four documents and the query `best car insurance`. Each document is shown by its term counts after [[text-processing-and-indexing|text processing]]: lowercasing, stop-word removal, and folding plurals such as *rates* to *rate*.

- $d_1$, a headline about car insurance rates: *car insurance rates*.
- $d_2$, a car review that repeats *car* and never mentions insurance.
- $d_3$, a page about auto insurance that says *auto* where others say *car*.
- $d_4$, a longer page about car loans and their rates.

| Term | $d_1$ | $d_2$ | $d_3$ | $d_4$ | query |
|---|---|---|---|---|---|
| auto | 0 | 1 | 3 | 0 | 0 |
| best | 0 | 2 | 1 | 2 | 1 |
| car | 1 | 5 | 0 | 3 | 1 |
| insurance | 1 | 0 | 2 | 0 | 1 |
| loan | 0 | 0 | 0 | 4 | 0 |
| rate | 1 | 0 | 0 | 3 | 0 |

A reader looking for car insurance would want $d_1$ and $d_3$, and would not want $d_2$ or $d_4$. That judgment is the yardstick for every scoring function below. The table is the collection's **term-document count matrix**, with one row per term and one column per document.

## Term frequency

The **term frequency** $\mathit{tf}_{t,d}$ is the number of times term $t$ occurs in document $d$. Representing a document by the term frequencies of its terms, and nothing else, is the **bag-of-words** model. Word order is discarded, so *Mary is quicker than John* and *John is quicker than Mary* have identical representations.

That loss seems severe. But for judging what a document is about, which words occur and how often turns out to carry most of the information. Phrases and word order are handled separately, with [[phrase-queries|positional indexes]].

A first ranking function simply adds up the term frequencies of the query terms:

$$\text{score}(q, d) = \sum_{t \in q} \mathit{tf}_{t,d}.$$

**Check your understanding.** Before reading the table below, which document will this **overlap score** put first for `best car insurance`?

The car review $d_2$, which the reader does not want. The score reads the query rows of the count matrix and adds them:

| Document | best + car + insurance | Overlap score |
|---|---|---|
| $d_1$ | 0 + 1 + 1 | 2 |
| $d_2$ | 2 + 5 + 0 | 7 |
| $d_3$ | 1 + 0 + 2 | 3 |
| $d_4$ | 2 + 3 + 0 | 5 |

The ranking is $d_2$, $d_4$, $d_3$, $d_1$: the two documents the reader does not want come first. The overlap score has two flaws, and both show here.

- **All terms count equally.** A match on a word that appears in nearly every document counts as much as a match on a word that appears in very few, although the rare word says far more about whether the document is on topic.
- **Repetition counts without limit.** Five occurrences of *car* outweigh a document that matches the whole query once.

The first flaw is about the collection, not the document. Fixing it needs a measure of how rare each term is.

## Inverse document frequency

A term is informative when it is rare: it appears in few documents, so its presence distinguishes those documents from the rest. The **document frequency** $\mathit{df}_t$ is the number of documents containing $t$. For a collection of $N$ documents, the **inverse document frequency** is

$$\mathit{idf}_t = \log_{10} \frac{N}{\mathit{df}_t}.$$

A term in every document has $\mathit{idf} = \log 1 = 0$. A term in one document in a million has $\mathit{idf} = 6$. The logarithm compresses the range, so a term a thousand times rarer gets a weight 3 higher, not a thousand times higher. The base of the logarithm does not affect rankings, since changing it multiplies every weight by the same constant.

In the running example, $N = 4$. The document frequencies are read off the count matrix by counting the nonzero entries in each row:

| Term | $\mathit{df}_t$ | $N / \mathit{df}_t$ | $\mathit{idf}_t$ |
|---|---|---|---|
| auto | 2 | 4/2 | 0.301 |
| best | 3 | 4/3 | 0.125 |
| car | 3 | 4/3 | 0.125 |
| insurance | 2 | 4/2 | 0.301 |
| loan | 1 | 4/1 | 0.602 |
| rate | 2 | 4/2 | 0.301 |

*Insurance* occurs in half the documents and *car* in three-quarters, so *insurance* gets the larger weight, 0.301 against 0.125. With only four documents the possible values are coarse, just 0, 0.125, 0.301 and 0.602, but the order is what matters.

### Why document frequency, not total count?

Document frequency is used rather than **collection frequency**, the total number of occurrences, because it measures how widely a term is spread across documents. Discrimination depends on that spread. As described in [[term-statistics|term statistics]], *try* and *insurance* have nearly equal collection frequencies in Reuters, but *insurance* is concentrated in far fewer documents. It is the better discriminator, and only document frequency shows it.

The running example shows the same thing on a small scale. *Auto* and *loan* each occur 4 times in all. But *loan* is confined to one document and *auto* is spread over two, so *loan* gets the higher IDF.

### IDF on a real collection

Manning, Raghavan, and Schütze (2008, §6.2.1) give document frequencies from the Reuters RCV1 collection, which has $N = 806{,}791$ documents:

| Term | $\mathit{df}_t$ | $\mathit{idf}_t$ |
|---|---|---|
| auto | 6,723 | 2.08 |
| car | 18,165 | 1.65 |
| insurance | 19,241 | 1.62 |
| best | 25,235 | 1.50 |

The differences are modest because all four terms are moderately common. (The textbook's tables draw on different versions of the Reuters data. That is why *insurance* has a different document frequency here than in the comparison described in [[term-statistics|term statistics]].) For a term such as *the*, present in nearly every document, the weight would be close to zero. For a rare technical term it would be several times larger.

### The shape of the IDF curve

{{figure: idf-curve.svg | IDF against document frequency for a collection the size of Reuters RCV1. On a linear axis (left), notice that the weight falls steeply over the first few thousand documents and is nearly flat after that, so most of its range separates rare terms from one another. On a logarithmic axis (right) the same function is a straight line: every tenfold drop in document frequency adds 1 to the weight, or about 3.3 bits on the right-hand scale. The four Reuters terms of the table sit close together near the middle.}}

The left panel of the figure shows why the logarithm is there. Without it, $N/\mathit{df}_t$ would give a term in one document 806,791 times the weight of a term in every document, and one rare word in a query would swamp everything else. With it, the largest possible weight is $\log_{10} 806{,}791 \approx 5.91$.

The right panel plots the same function against $\log \mathit{df}_t$, where it is a straight line of slope $-1$: $\mathit{idf}_t = \log N - \log \mathit{df}_t$. A term's weight depends only on how many powers of ten separate its document frequency from the collection size.

The idea originated with Karen Spärck Jones (1972). She showed experimentally that weighting terms by a decreasing function of how many documents they occur in improved retrieval. She presented this as a statistical interpretation of **term specificity**: a term's specificity is judged by how many documents it is used in, not by its meaning.

IDF measures a term across the collection, and term frequency measures it within a document. The next step puts them together.

## Combining them

The **TF-IDF weight** of term $t$ in document $d$ is the product

$$\text{tf-idf}_{t,d} = \mathit{tf}_{t,d} \times \mathit{idf}_t.$$

It is highest when a term occurs many times in a few documents. It is lower when the term occurs fewer times or in more documents, and it is zero when the term occurs in every document. Replacing raw term frequency in the overlap score gives

$$\text{score}(q, d) = \sum_{t \in q} \text{tf-idf}_{t,d}.$$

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

IDF has done part of the job. *Insurance*, the rarer and more specific query term, now counts for more than twice as much per occurrence as *best* or *car*, and the auto-insurance page $d_3$ rises from third to second. But two problems remain:

- **$d_2$ is still first.** Five occurrences of *car* at 0.125 each outweigh anything $d_1$ can offer.
- **$d_1$ is last.** It matches two of the three query terms and is exactly what the reader wants, but it is short and every count in it is 1.

These are the two problems the rest of the topic fixes. [[tf-idf-variants|Sublinear term frequency]] stops repetition from counting without limit. The [[cosine-similarity|length normalization]] of cosine similarity stops long documents from collecting large scores merely by being long. With both, $d_1$ ranks first and $d_3$ second.

### Repetition on Reuters statistics

The running example's counts are small. With counts of a realistic size, the first problem is starker. Take three made-up documents and score them for the query `car insurance`, with the Reuters IDFs above rounded to two decimals (*car* 1.65, *insurance* 1.62):

| Document | car | insurance | TF-IDF score |
|---|---|---|---|
| A | 100 | 0 | 165.00 |
| B | 1 | 1 | 3.27 |
| C | 10 | 2 | 19.74 |

A never mentions insurance, yet it outscores C, which uses both query terms, by more than eight times. Raw term frequency lets one heavily repeated term carry a document a long way. That weakness motivates the [[tf-idf-variants|sublinear scaling]] of term frequency, which returns to these three documents. Longer documents also tend to have larger term frequencies, which motivates the [[cosine-similarity|length normalization]] of the next article.

### IDF and single-term queries

**Check your understanding.** The query `car` has one term. Does IDF change how it ranks the running example?

It does not. For a query of one term, every document's score is multiplied by the same IDF value, so the order is unchanged. The query `car` scores the documents 0.125, 0.625, 0 and 0.375. That is 0.125 times their counts of *car*, 1, 5, 0 and 3, and it ranks them exactly as the counts do.

IDF affects ranking only when a query has more than one term. It decides how much each query term contributes relative to the others. In `best car insurance`, it ensures that a match on *insurance* counts for more than a match on *best*.

## Points that are easy to confuse

- **TF belongs to a term in a document; IDF belongs to a term in a collection.** A term has one IDF, shared by every document, and a TF-IDF weight for every document. Adding a document to the collection can change the IDF, and so the weights, of terms in documents that were not touched.
- **IDF is not a stop list.** A term in every document gets weight zero, which acts like removing it. But a common term that misses a few documents keeps a small positive weight. In the running example *best* is in three of the four documents and still counts 0.125 per occurrence.
- **The query side and the document side are separate choices.** The score above weights documents by TF-IDF and counts each query term once. Other schemes put IDF only on the query side, or on both. [[tf-idf-variants|Variants of TF-IDF]] names these choices.
- **"TF-IDF" names a family.** Libraries differ in the base of the logarithm, in smoothing (for example $\log \frac{1 + N}{1 + \mathit{df}_t} + 1$), and in whether term frequency is dampened. Two implementations can give different numbers for the same data. The ideas are the same.

## Why IDF works

IDF was introduced as an empirical observation. Several later arguments have tried to explain why it works, and Robertson (2004) reviews them:

- **Information theory.** If a term occurs in a fraction $\mathit{df}_t / N$ of documents, then $\log(N/\mathit{df}_t)$ is the information, in the sense of Shannon, gained on learning that a document contains it. Rare terms are surprising and therefore informative. Robertson finds justifications along these lines problematic, and regards the probabilistic argument as the sounder one.
- **Probability of relevance.** The [[binary-independence-model|Binary Independence Model]] derives a term weight from the probabilities that a term appears in relevant and nonrelevant documents. When nothing is known about which documents are relevant, the weight reduces to approximately $\log(N/\mathit{df}_t)$. IDF is what the probabilistic model prescribes in the absence of relevance information.
- **Discrimination.** A term that occurs in nearly every document divides the collection into one large group and a few exceptions, which does little to separate relevant from nonrelevant documents. A term in few documents divides it sharply.

### The information-theoretic reading, worked

Pick a document at random from Reuters. The probability that it contains *car* is $18{,}165 / 806{,}791 \approx 0.0225$. Learning that it does is a moderately surprising event. Shannon's measure of the surprise, $-\log_2 0.0225$, is 5.47 bits. That is the IDF of *car* measured in bits instead of powers of ten: $1.648 \times \log_2 10 \approx 5.47$. The right-hand axis of the IDF figure gives every term's weight in these units.

The reading also explains why IDFs are added. Suppose occurrences of different terms were independent. Then the probability that a random document contains both *car* and *insurance* would be the product $0.0225 \times 0.0238 \approx 0.000537$. The information in that joint event would be the sum $1.648 + 1.623 = 3.270$ in base 10, since the logarithm turns the product into a sum. Summing IDFs over the matched query terms therefore ranks a document by how improbable its pattern of matches would be by chance.

The reading has two weak points. The independence assumption is plainly false for *car* and *insurance*, and the argument says nothing about relevance. The probabilistic reading below starts from relevance instead.

### The probabilistic reading, in one line

The Binary Independence Model, without relevance information, gives each matching term the weight $\log \frac{N - \mathit{df}_t}{\mathit{df}_t}$ (the derivation is in [[binary-independence-model|its article]]). For rare terms the $-\mathit{df}_t$ in the numerator hardly matters: for *car* in Reuters the two weights are 1.638 and 1.648.

They part company for common terms. A term in half the documents gets IDF $\log 2 \approx 0.301$, but probabilistic weight $\log 1 = 0$. A term in more than half gets a negative probabilistic weight, which practical systems clip at zero. This clipped form is the "probabilistic IDF" option of the SMART notation in [[tf-idf-variants|variants of TF-IDF]].

These arguments, the probabilistic one above all, suggest why TF-IDF works: it approximates quantities that more principled models derive. That is one reason it has lasted. Its components survive, in refined forms, in [[okapi-bm25|BM25]] and in many features used by learned rankers.

## What we have learned

A TF-IDF weight multiplies how often a term occurs in a document by how rare the term is in the collection. On the running example, IDF lifted the auto-insurance page from third to second, because *insurance* is the rarer query term. IDF can be read as the information in a match, and it approximates the probabilistic weight without relevance information, the sounder of the two justifications.

Raw counts still let the long car review win, and they leave the short headline $d_1$, the best match, in last place. The weights do not yet account for how long a document is. If documents are vectors of these weights, can we compare their directions instead of their sizes? The next article, [[cosine-similarity|Cosine Similarity]], takes up that question.

Every number in the running example and the Reuters examples is computed by `tools/experiments/vsm/running_example.py` in the site repository, and the figures by `tools/figures/tf-idf.py`.

## References

- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 6.2 and 6.4. Cambridge University Press.
- Robertson, S. (2004). Understanding inverse document frequency: On theoretical arguments for IDF. *Journal of Documentation*, 60(5), 503–520.
- Spärck Jones, K. (1972). A statistical interpretation of term specificity and its application in retrieval. *Journal of Documentation*, 28(1), 11–21.
