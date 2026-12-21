---
title: Variants of TF-IDF Weighting
summary: How the basic TF-IDF weight is varied, and how the variants were judged. Logarithmic and maximum term frequency, on three Reuters-weighted documents and the four-document running example; the SMART notation, checked against Manning, Raghavan and Schütze's Figure 6.15, with lnc.ltc worked by hand and eight schemes compared on the running example; Salton and Buckley's comparison of 287 schemes, where a sixth collection reversed the verdict of five; pivoted length normalization, from Singhal, Buckley and Mitra's length bins on TREC to a tilted line and one learned slope, with the analysis repeated on Cranfield; three worked problems.
tags: information retrieval, vector space model, TF-IDF, term weighting
parent: vector-space-model
---

A TF-IDF weighting scheme names three choices in SMART letters: a term frequency form, a document frequency form and a normalization. On three Reuters-weighted documents, logarithmic term frequency ranks a document matching both query terms above one that repeats one term a hundred times. On the four-document running example, every length-normalized scheme compared ranks the same two documents first ($d_1$ and $d_3$; lnc.ltc: 0.705 and 0.670). A scheme Salton and Buckley (1988) recommended from five test collections ranked 116th of 287 on a sixth. Singhal, Buckley and Mitra (1996) found cosine normalization retrieving short TREC documents more often than they were relevant, and long ones less often; pivoting it with a slope learned on other queries raised average precision 10.7%. On held-out Cranfield queries pivoting gained about 1%.

A document that says *car* a hundred times and never says *insurance* is a poor answer to the query `car insurance`. Raw TF-IDF ranks it far above a document that says *car* ten times and *insurance* twice: 165.00 against 19.74, with the Reuters IDFs of [[tf-idf|TF-IDF Weighting]] (*car* 1.65, *insurance* 1.62). Length distorts scores in a second way. In the four documents of the running example, scored for `best car insurance`, the headline $d_1$ (*car insurance rates*) is the best match but has the smallest weights, because every count in it is 1. [[cosine-similarity|Cosine Similarity]] put it first only by dividing every document's weights by the document's length. Whether that division treats long documents fairly is a question relevance judgments can answer, and Singhal, Buckley and Mitra (1996) found on TREC that it does not.

A **weighting scheme** fixes three things for the documents and three for the query: how a term's count becomes a weight, whether that weight is multiplied by a document frequency factor such as IDF, and how the vector is normalized for length. Each choice is a guess about what in a text signals relevance, and the guesses decide the ranking: the eight schemes compared below put the running example's four documents in four different orders. The SMART notation names a scheme by six letters, so that a name such as lnc.ltc is a complete recipe that another system can reproduce.

This article assumes [[tf-idf|TF-IDF Weighting]] and [[cosine-similarity|Cosine Similarity]], whose running example it continues: the headline $d_1$, the car review $d_2$, the auto-insurance page $d_3$ that never says *car*, and the car-loan page $d_4$. It is the home of sublinear term frequency, maximum term frequency normalization, the SMART notation and pivoted length normalization. It follows Manning, Raghavan and Schütze (2008, §6.4, with Example 6.4 of §6.3.2), Salton and Buckley (1988) and Singhal, Buckley and Mitra (1996). Logarithms are base 10. The running-example numbers and the three Reuters documents are computed by `tools/experiments/vsm/running_example.py` in the site's repository, the Cranfield analysis by `tools/experiments/vsm/cranfield_pivot.py` (deterministic; no random choices) and the figures by `tools/figures/tf-idf-variants.py`.

## Sublinear term frequency

A document that uses a term twenty times is probably more about it than a document that uses it once, but Manning, Raghavan and Schütze (2008, §6.4.1) find it unlikely that the twenty occurrences carry twenty times the significance. Raw TF-IDF assumes that they do, because a weight proportional to the count grows without limit. **Sublinear term frequency** replaces the count by its logarithm:

$$\mathit{wf}_{t,d} = \begin{cases} 1 + \log_{10} \mathit{tf}_{t,d} & \text{if } \mathit{tf}_{t,d} > 0, \\ 0 & \text{otherwise,} \end{cases}$$

where $\mathit{tf}_{t,d}$ is the number of times term $t$ occurs in document $d$. The weight of $t$ in $d$ becomes $\mathit{wf}_{t,d} \times \mathit{idf}_t$ (Manning, Raghavan and Schütze, 2008, Equations 6.13 and 6.14).

| $\mathit{tf}$ | 1 | 2 | 10 | 20 | 100 |
|---|---|---|---|---|---|
| $\mathit{wf}$ | 1.0 | 1.3 | 2.0 | 2.3 | 3.0 |

Each tenfold increase in the count adds exactly 1 to the weight, because $\log_{10}(10x) = 1 + \log_{10} x$. The "1 +" matters: without it a term occurring once would get $\log_{10} 1 = 0$, the same weight as a term that does not occur.

{{figure: tf-components.svg | The term frequency components of the SMART notation for counts from 1 to 20. Left: raw counts grow without limit, while the logarithmic and Boolean forms stay small. Right, on a scale where the dampened forms can be told apart: the logarithm keeps rising slowly, and augmented frequency is a straight line from about 0.5 to 1 whose slope depends on the document's largest count. Notice that the same count of 5 gets 1.0 in a document whose largest count is 5 and 0.625 in one whose largest count is 20.}}

The effect on ranking can be large. The three documents of [[tf-idf|TF-IDF Weighting]], scored for `car insurance` with the Reuters IDF values rounded to two decimals (*car* 1.65, *insurance* 1.62), give:

| Document | Raw TF-IDF score | Sublinear score |
|---|---|---|
| A: *car* 100 times, no *insurance* | 165.00 | 4.95 |
| B: *car* once, *insurance* once | 3.27 | 3.27 |
| C: *car* 10 times, *insurance* twice | 19.74 | 5.41 |

With raw counts, document A, which never mentions insurance, outscores C by more than eight times. With sublinear weights, C, which matches both query terms, ranks first: its *car* weighs $2 \times 1.65 = 3.30$ and its *insurance* $1.30 \times 1.62$, while A's hundred occurrences of *car* weigh only $3 \times 1.65 = 4.95$. Repetition still counts, but far more slowly: a hundred occurrences now weigh less than a match on both terms. The logarithm slows repetition without capping it; with the same IDF, *car* 10,000 times would weigh $5 \times 1.65 = 8.25$, above C's 5.41. Comparing three novels in [[cosine-similarity|Cosine Similarity]] shows the same effect on the similarity of one document to another.

The logarithm dampens every count by the same rule, whatever the document. It does nothing about a second source of large counts: a long document repeats everything more often than a short one on the same subject.

## Maximum term frequency normalization

Manning, Raghavan and Schütze (2008, §6.4.2) motivate the next variant with an extreme case. Append a copy of a document to itself. The new document is no more relevant to any query than the original, yet every count doubles, and so does its raw TF-IDF score. **Maximum term frequency normalization** removes this anomaly by dividing each count by the largest count in the same document:

$$\mathit{ntf}_{t,d} = a + (1 - a)\,\frac{\mathit{tf}_{t,d}}{\mathit{tf}_{\max}(d)},$$

where $\mathit{tf}_{\max}(d)$ is the count of the document's most frequent term and $a$, between 0 and 1, is a smoothing term. Doubling a document doubles both $\mathit{tf}_{t,d}$ and $\mathit{tf}_{\max}(d)$, so the ratio, and the weight, are unchanged. The smoothing term keeps a modest change in a small count, say from 1 to 2, from swinging the weight widely. Manning, Raghavan and Schütze (§6.4.2) say that $a$ is generally set to 0.4, and that some early work used 0.5. With $a = 0.4$ and $\mathit{tf}_{\max} = 10$, a term occurring once gets 0.46, five times 0.7, and ten times 1.0.

The form with $a = 0.5$ is **augmented term frequency**, $0.5 + 0.5\,\mathit{tf}/\mathit{tf}_{\max}$, which keeps every weight between 0.5 and 1. In the running example, the car review $d_2$ has counts *car* 5, *best* 2 and *auto* 1, so $\mathit{tf}_{\max} = 5$. The augmented weights are $0.5 + 0.5 \times 5/5 = 1.0$, $0.5 + 0.5 \times 2/5 = 0.7$ and $0.5 + 0.5 \times 1/5 = 0.6$. Five occurrences of *car* now count for less than twice one occurrence of *auto*.

Dividing by one count makes every weight hostage to that count. Manning, Raghavan and Schütze (§6.4.2) list three consequences:

- **The weights are unstable.** A change in the stop list can change which term is most frequent, and with it every weight in the document, so the method is hard to tune.
- **One outlier lowers everything.** A term with an unusually large count, not representative of the document's content, lowers the weights of all the others.
- **The shape of the counts is lost.** A document whose most frequent term occurs about as often as many others should be weighted differently from one whose counts are skewed.

Singhal, Buckley and Mitra (1996, §5) give a case of the third kind. A query term occurs five times in a document $D_1$ whose other terms occur once each, and five times in a document $D_2$ whose other terms also occur five times each. $D_1$ is "possibly more interesting", in their words (§5), but under maximum term frequency normalization the query term gets the same weight in both. They argue that the average count in a document is the better measure of its verbosity, a choice that returns below as the L component. They also point out (§1) that dividing by the largest count corrects only for larger counts, not for the larger number of distinct terms a long document has, so used alone it is a weak normalization that favors long documents.

## The SMART notation

Term frequency can be raw, logarithmic or divided by the largest count, IDF can be applied or not, and length can be normalized in several ways; the combinations need names. The SMART system named each weighting scheme by three letters for the documents and three for the query, written `ddd.qqq`. The first letter of each triple gives the term frequency component, the second the document frequency component, and the third the normalization (Manning, Raghavan and Schütze, 2008, §6.4.3). The letters below follow their Figure 6.15; they note (§6.5) that not all published versions of the notation are consistent. Salton and Buckley (1988, Table 1) used earlier letters (b, t, n for binary, raw and augmented term frequency; x, f, p for none, IDF and probabilistic IDF; x, c for no normalization and cosine), in which the scheme they labeled "best fully weighted" is written `tfc.nfx` (their Table 2).

| Letter | Term frequency | Letter | Document frequency | Letter | Normalization |
|---|---|---|---|---|---|
| n | natural: $\mathit{tf}$ | n | none: 1 | n | none |
| l | logarithm: $1 + \log \mathit{tf}$ | t | IDF: $\log(N/\mathit{df})$ | c | cosine |
| a | augmented: $0.5 + 0.5\,\mathit{tf}/\mathit{tf}_{\max}$ | p | probabilistic IDF: $\max(0, \log\frac{N - \mathit{df}}{\mathit{df}})$ | u | pivoted unique |
| b | Boolean: 1 if $\mathit{tf} > 0$ | | | b | byte size: $1/\mathit{CharLength}^{\alpha}$, $\alpha < 1$ |
| L | log average: $(1 + \log \mathit{tf})/(1 + \log \mathrm{ave}_{t \in d}\,\mathit{tf})$ | | | | |

Here $N$ is the number of documents in the collection, $\mathit{df}$ the number that contain the term, and $\mathit{CharLength}$ the number of characters in the document. A weight is the product of the first two components, divided by the factor the third names. Reading a name is mechanical: ltc means "logarithmic term frequency, times IDF, then cosine normalization", and nnn means the raw count. The score of a document is the dot product of its weight vector with the query's.

**Example (one letter, three meanings).** The letter n means "natural" in the first position and "none" in the second and third, and b means Boolean in the first position and byte size in the third. A letter is read by its position: in bnn, the b is a Boolean term frequency and the two n's say that nothing else is applied.

Manning, Raghavan and Schütze (§6.4.3) call **lnc.ltc** "a very standard weighting scheme". Documents get logarithmic term frequency, no IDF ("for both effectiveness and efficiency reasons"), and cosine normalization. Queries get logarithmic term frequency, IDF, and cosine normalization. IDF on the query side is enough to weight every matching term, because each query term's weight multiplies the matching document weight. Leaving it off the documents also keeps their weights fixed when the collection changes and every document frequency changes with it; Salton and Buckley (1988, §4.2) recommend dropping the document IDF for that reason in collections whose makeup changes often. Singhal, Buckley and Mitra (1996, §3) report that in their TREC experiments the IDF factor was used only in the query weights.

### lnc.ltc on Manning, Raghavan and Schütze's Example 6.4

Manning, Raghavan and Schütze (2008, Example 6.4 in §6.3.2) score the query `best car insurance` against a document containing *auto* and *car* once and *insurance* twice, such as *car insurance auto insurance*. The document frequencies are hypothetical, in a collection of $N = 1{,}000{,}000$ documents. The book's version uses a simpler weighting, IDF alone for the query and length-normalized raw counts for the document, and gets a score of 3.28. Under lnc.ltc the calculation is:

| Term | $\mathit{df}$ | Query: $\mathit{tf}$ | Query: $\mathit{tf}$ weight × IDF | Query: normalized | Document: $\mathit{tf}$ | Document: $1 + \log \mathit{tf}$ | Document: normalized | Product |
|---|---|---|---|---|---|---|---|---|
| auto | 5,000 | 0 | 0 | 0 | 1 | 1.0 | 0.52 | 0 |
| best | 50,000 | 1 | 1 × 1.3 = 1.3 | 0.34 | 0 | 0 | 0 | 0 |
| car | 10,000 | 1 | 1 × 2.0 = 2.0 | 0.52 | 1 | 1.0 | 0.52 | 0.27 |
| insurance | 1,000 | 1 | 1 × 3.0 = 3.0 | 0.78 | 2 | 1.3 | 0.68 | 0.53 |

The query vector's length is $\sqrt{1.3^2 + 2.0^2 + 3.0^2} \approx 3.83$, and the document's is $\sqrt{1^2 + 1^2 + 1.3^2} \approx 1.92$. The score is the sum of the products, $0.27 + 0.53 = 0.80$. *Insurance* contributes most: it has the highest IDF, so it carries the most weight in the query, and it occurs twice in the document.

### lnc.ltc on the running example

The running example's query is the same, `best car insurance`, with IDFs from its own four documents: 0.125 for *best* and *car*, 0.301 for *insurance*. Each query term occurs once, so its ltc weight is its IDF divided by the query vector's length, $\sqrt{0.125^2 + 0.125^2 + 0.301^2} \approx 0.349$. That gives 0.358, 0.358 and 0.862. On the document side, take the auto-insurance page $d_3$ (*auto* 3, *best* 1, *insurance* 2):

| Term | $d_3$: $\mathit{tf}$ | $1 + \log \mathit{tf}$ | normalized (÷ 2.208) | query ltc | product |
|---|---|---|---|---|---|
| auto | 3 | 1.477 | 0.669 | 0 | 0 |
| best | 1 | 1.000 | 0.453 | 0.358 | 0.162 |
| car | 0 | 0 | 0 | 0.358 | 0 |
| insurance | 2 | 1.301 | 0.589 | 0.862 | 0.508 |

The document's length is $\sqrt{1.477^2 + 1^2 + 1.301^2} \approx 2.208$, and the score is $0.162 + 0.508 = 0.670$. The headline $d_1$ has three terms that each occur once, so each normalized weight is $1/\sqrt{3} \approx 0.577$. Its score is $0.577 \times (0.358 + 0.862) \approx 0.705$. Values are rounded to three decimals and computed without intermediate rounding.

### Eight schemes on the running example

The table scores the running example for `best car insurance` under eight schemes, from the raw overlap count to fully dampened and normalized weights. The first row is the overlap score and the second the TF-IDF score of [[tf-idf|TF-IDF Weighting]]. The documents a reader would want are $d_1$ and $d_3$.

| Scheme | $d_1$ | $d_2$ | $d_3$ | $d_4$ | Ranking |
|---|---|---|---|---|---|
| nnn.bnn | 2.000 | 7.000 | 3.000 | 5.000 | $d_2, d_4, d_3, d_1$ |
| ntn.bnn | 0.426 | 0.875 | 0.727 | 0.625 | $d_2, d_3, d_4, d_1$ |
| ntn.ntn | 0.106 | 0.109 | 0.197 | 0.078 | $d_3, d_2, d_1, d_4$ |
| ntc.ntc | 0.686 | 0.425 | 0.516 | 0.086 | $d_1, d_3, d_2, d_4$ |
| ltc.ltc | 0.686 | 0.333 | 0.632 | 0.114 | $d_1, d_3, d_2, d_4$ |
| lnc.ltc | 0.705 | 0.455 | 0.670 | 0.339 | $d_1, d_3, d_2, d_4$ |
| anc.atc | 0.705 | 0.447 | 0.655 | 0.331 | $d_1, d_3, d_2, d_4$ |
| bnc.btc | 0.705 | 0.413 | 0.705 | 0.358 | $d_1 = d_3, d_2, d_4$ |

Reading down the table, one component at a time:

- **IDF** (nnn.bnn to ntn.bnn) moves $d_3$ up, because its query match is on *insurance*, the rarer term. Putting IDF on the query side as well (ntn.ntn) multiplies each matching term's score by its IDF a second time, and moves $d_3$ to first.
- **Cosine normalization** (ntn.ntn to ntc.ntc) puts the short headline $d_1$ first. Without it, $d_1$ had the smallest weights because every count in it is 1.
- **Logarithmic term frequency** (ntc to ltc) leaves $d_1$ unchanged, since all its counts are 1. It cuts the car review $d_2$ from 0.425 to 0.333, since its five occurrences of *car* now weigh $1 + \log 5 \approx 1.70$, and it lifts $d_3$.
- **Dropping IDF from documents** (ltc to lnc) helps the car-loan page $d_4$ most, from 0.114 to 0.339. Under ltc, the rare term *loan* had a large weight, which made $d_4$'s vector long and every other component of it small after normalization. IDF on the document side affects scores even through terms the query does not contain, because they enter the length.
- **Boolean term frequency** (bnc.btc) discards counts entirely.

**Example (a tie under Boolean weights).** The last scheme, bnc.btc, records only whether each term is present, and it cannot tell $d_1$ from $d_3$. Each has three distinct terms and matches two of the query's three: *insurance*, and one term of IDF 0.125. So they tie at 0.705.

Once lengths are normalized, every scheme in the table puts the documents in the order $d_1$, $d_3$, $d_2$, $d_4$ (bnc.btc with $d_1$ and $d_3$ tied), and the schemes differ only in their margins. Four documents and one query cannot say which scheme is better; that needs many queries with relevance judgments, measured by the methods of [[retrieval-evaluation|Retrieval Evaluation]]. The demo in [[cosine-similarity|Cosine Similarity]] computes any of these schemes on the running example and on edited versions of it.

## Which scheme is best depends on the collection

Salton and Buckley (1988, §3) compared term frequency, document frequency and normalization components on the SMART system. They tried 1,800 combinations of term frequency, document frequency and normalization components, of which 287 were distinct, on six test collections, scoring each by precision averaged at recall 0.25, 0.50 and 0.75 over each collection's queries. On five collections (CACM, CISI, CRAN, INSPEC and MED, Table 4) the same schemes did well and the same schemes did poorly, with a few exceptions. Two schemes with cosine-normalized document weights and augmented, IDF-weighted query terms, `tfc.nfx` and `txc.nfx`, performed comparably on all five, and the authors recommend them for natural-language texts and abstracts. The differences were large: on CACM, `tfc.nfx` ranked first of the 287 schemes with average precision 0.3630, and coordination-level matching of binary vectors, which counts the query terms a document contains, ranked 196th with 0.1848 (Table 4).

The sixth collection reversed the verdict. On NPL, 11,429 documents with 100 queries, `tfc.nfx` ranked 116th of the 287 schemes (average precision 0.1933), and the best probabilistic scheme, `nxx.bpx`, ranked second (0.2752) (Table 5). The authors trace the reversal to the collection itself (§3). NPL was available only as vectors of index terms, its documents and queries were much shorter than the others', each query term occurred exactly once in its query, and terms occurred on average 1.21 times in a document, so that term frequency weighting and length normalization "cannot perform their intended function." They conjecture that NPL's terms were carefully chosen controlled terms. Results on NPL had earlier been used to claim that probabilistic term weighting was superior; Salton and Buckley conclude that their results do not support the claim for conventional natural-language documents and queries.

Their recommendations (§4) therefore make each choice depend on the collection:

- **Term frequency.** For short queries, in which every term matters, use augmented term frequency; for long queries, raw term frequency. For documents with a technical vocabulary (CRAN, MED), use augmented term frequency; for a more varied vocabulary, raw counts; for short documents that may use a controlled vocabulary, Boolean weights.
- **Document frequency.** IDF and probabilistic IDF behave alike, and they normally use IDF, dropping it from document weights in collections whose makeup changes often.
- **Normalization.** Use cosine normalization when document vectors vary widely in length, as they normally do; for short documents of similar length it can be left out. Normalizing the query does not change the ranking, since it multiplies every document's score by the same factor.

Their abstract summarizes some twenty years of experiments: single terms with suitable weights retrieve better than more elaborate representations of text, and that result depends heavily on the choice of weights. Their case for cosine normalization (§2) rests on an assumption about relevance. A long document is represented by many terms, so it has a better chance of matching a query, and "Normally, all relevant documents should be treated as equally important for retrieval purposes." Salton and Buckley assume that equalizing the lengths of the vectors puts relevant documents of all lengths on the same footing. Whether it does, that is, whether documents of each length are retrieved about as often as they are relevant, is a measurable question; the next section measures it.

## Pivoted length normalization

Cosine normalization divides each document's weights by the length of its weight vector, so that every document vector has length 1. Singhal, Buckley and Mitra (1996, §1) name two reasons long documents need some such correction: they use the same terms repeatedly, so their term frequencies are larger, and they contain more distinct terms, so they match more queries. Cosine normalization corrects for both at once. Manning, Raghavan and Schütze (2008, §6.4.4) add that long documents come in two kinds: verbose documents that repeat the same content, where length does not change the relative weights of terms, and documents covering several topics, where a query matches only a small part. [[okapi-bm25|Okapi BM25]] builds the same two kinds, as the verbosity and scope hypotheses, into its length factor; that page gives their source. Singhal and colleagues tested whether cosine normalization retrieves documents of each length as often as documents of that length are relevant.

### Measuring the mismatch on TREC

Singhal, Buckley and Mitra's measurement compares, for one normalization, two distributions over document length (1996, §2.1):

- **Bins.** They sorted the 741,856 documents of TREC disks one and two by length in bytes and cut the list into bins of 1,000 documents, 742 bins in all, each represented by its median length.
- **Relevance by bin.** For TREC queries 151 to 200 they took the 9,805 pairs of a query and a relevant document and counted how many fell in each bin. That estimates $P(D \in \text{bin} \mid D \text{ relevant})$.
- **Retrieval by bin.** They retrieved the top 1,000 documents for each query with lnc.ltc, 50,000 pairs, and counted in the same way, which estimates $P(D \in \text{bin} \mid D \text{ retrieved})$.

Plotted against the bins' median lengths, the two curves cross. Short documents were retrieved with a higher probability than their probability of relevance, and long documents with a lower one (§2.1, Figure 1). The authors say that this "reinforces the long held belief" that cosine normalization favors short documents. They measured the mismatch and did not derive its cause; their later analysis of the cosine factor (below) explains only its behavior at the extreme end of the length range.

### The correction, derived

Here is the plan of the derivation of pivoted normalization: find the simplest change to the normalization factor that corrects both errors, then remove one of its two parameters.

The higher a document's normalization factor, the lower its scores, and so the lower its chance of being retrieved (§2.2). To retrieve long documents more often, their factor must go down. To retrieve short documents less often, theirs must go up. At the length where the two curves cross it should stay as it is. The simplest function that does all three is a straight line through the old factor at the crossing point, tilted to be flatter than the identity. Call the crossing point the **pivot** $p$ and the new line's gradient the **slope** $s$. The line through $(p, p)$ with gradient $s$ is

$$\text{pivoted factor} = p + s\,(\text{old factor} - p) = (1 - s)\,p + s \times \text{old factor},$$

which is Equation 1 of Singhal, Buckley and Mitra (1996, §2.2). Where cosine normalization divides by the vector length $\lvert \vec{V}(d) \rvert$, pivoted normalization divides by

$$(1 - s)\,p + s\,\lvert \vec{V}(d) \rvert,$$

with $s < 1$. With $s = 1$ this is ordinary cosine normalization. Manning, Raghavan and Schütze (2008, §6.4.4, Equation 6.16) write the same factor as $a\lvert \vec{V}(d) \rvert + (1 - a)\,\mathit{piv}$.

**Example (which way the scores move).** With $s < 1$, a document longer than the pivot is divided by less than its length, so its score rises. The pivoted divisor minus the length is $(1 - s)\,p + s\,\lvert \vec{V}(d) \rvert - \lvert \vec{V}(d) \rvert = (1 - s)(p - \lvert \vec{V}(d) \rvert)$, which is negative exactly when the length exceeds the pivot. A document of exactly the pivot's length is unaffected, and shorter documents are divided by more than their length. With $p = 10$ and $s = 0.75$:

| Vector length | Cosine divisor | Pivoted divisor | Effect on score |
|---|---|---|---|
| 5 | 5 | 6.25 | × 0.80 |
| 10 | 10 | 10.0 | unchanged |
| 20 | 20 | 17.5 | × 1.14 |
| 40 | 40 | 32.5 | × 1.23 |

{{figure: pivot.svg | The normalization factor as a function of the old one, a document's vector length. Cosine normalization (dashed) uses the length itself. Pivoted normalization (solid) is a flatter line, with slope s = 0.75, that crosses the dashed line at the pivot p = 10. Follow the arrows at lengths 5, 20 and 40: the factor rises for documents shorter than the pivot, lowering their scores, and falls for longer ones, raising theirs.}}

Two parameters remain, and one of them can be removed (Singhal, Buckley and Mitra, 1996, §2.3). Multiplying every document's weights by the same constant does not change the ranking. Multiply them by $p$, which divides the denominator by $p$:

$$\frac{w}{(1 - s)\,p + s\,\lvert \vec{V}(d) \rvert} \;\propto\; \frac{w}{(1 - s) + s\,\dfrac{\lvert \vec{V}(d) \rvert}{p}}.$$

With $p$ fixed at the collection's average normalization factor, the denominator is $(1 - s) + s \times (\text{length} / \text{average length})$. A document of average length is divided by exactly 1, and only the slope has to be learned. The authors liken this to Robertson's notion that a document of average length is of "appropriate length" and call the slope a "belief in length" (§2.3). The same form is the length factor of [[okapi-bm25|Okapi BM25]], $(1 - b) + b \times L_d / L_{\mathrm{avg}}$, where $b$ plays the role of the slope; the identity of form is this page's observation.

### What the TREC experiments found

Singhal, Buckley and Mitra (1996, §3) fixed the pivot at the average cosine factor of lnc document vectors on TREC disks one and two, 13.36, and chose the slope by average precision on queries with relevance judgments. The best slope for TREC queries 151 to 200 was 0.75, which raised average precision by 11.7% over cosine normalization, from 0.2840 to 0.3171 (Table 1). On queries 1 to 150 the best slope was 0.70 (tied with 0.65), for an improvement of 11.9% (Table 2). Both slopes were chosen on the queries they were measured on. The slope chosen on queries 1 to 150, applied to queries 151 to 200, still gave 10.7% in place of 11.7%. The retrieval curve under pivoted normalization lay much closer to the relevance curve (Figure 3), which the authors take as strong support for their hypothesis that matching the two curves raises effectiveness. On six sub-collections of TREC, cosine normalization retrieved short documents too often and long ones too seldom in every one, pivoting reduced the gap in every one, and a slope learned on one collection was, in the authors' words, "within 5% of the best slope value" for each (§3, Figure 4).

Singhal, Buckley and Mitra (§4) found a second problem at the long end, which pivoting made worse. For the longest documents, in the last few bins, over 20,000 bytes and more than six times the collection's average, cosine normalization already retrieved slightly more often than they were relevant, and pivoted cosine normalization strongly favored them (Figure 5). The authors trace this to the cosine factor itself. With $1 + \log \mathit{tf}$ weights, most terms occur once and most weights are close to 1, so the cosine factor of a document behaves roughly like the square root of its number of distinct terms; on TREC it varied like that number raised to the power 0.6. They argue that, if terms occur independently, the chance of a match between a query and a document grows linearly with the number of distinct terms, so a normalization should grow linearly too. A factor that grows more slowly penalizes the longest documents too little.

**Pivoted unique normalization** therefore pivots the number of distinct terms in place of the vector length (§5). Because the number of distinct terms corrects only for the larger vocabulary of long documents, not for their larger counts, it is paired with a term frequency weight divided by the document's average term frequency, $\frac{1 + \log \mathit{tf}}{1 + \log(\text{average } \mathit{tf})}$, so that a term occurring an average number of times weighs 1. The authors call this term frequency factor L and the normalization u, which gives the document weighting Lnu, the "L" and "u" of the SMART notation. On queries 151 to 200 it improved average precision by 18.3% over cosine normalization and by 6.0% over the best pivoted cosine normalization (Table 3), and it removed the advantage that pivoted cosine had given the longest documents (Figure 6). A slope of 0.20 was effective across the TREC sub-collections. Manning, Raghavan and Schütze (2008, §6.4.4) note the claim that the factor of Equation 6.16 is well approximated by the pivoted number of distinct terms. A third variant, pivoted byte size normalization (the b of the notation), did slightly worse than pivoted unique normalization on clean text and is meant for collections made by optical character recognition, where errors inflate the count of distinct terms but distort byte sizes less (§6, Table 4).

Pivoting is not always appropriate. Manning, Raghavan and Schütze (2008, §6.4.4) give a collection of answers to frequently asked questions as a case where relevance may have little to do with length, and note that where the dependence is more complex than a straight line can follow, length can instead be one feature of a learned scoring function.

### Repeating the analysis on Cranfield

The analysis is easy to repeat on a small collection. Cranfield has 1,400 short documents, the titles and abstracts of aeronautics papers, and 225 queries with graded relevance judgments, of which any positive grade counts as relevant here. The script analyzes the text by lowercasing, keeping runs of letters and digits, removing a 33-word stop list (see [[stop-words|Stop Words]]) and applying the original Porter algorithm of [[porter-stemmer|The Porter Stemmer]] as implemented in NLTK (run with NLTK 3.10 under Python 3.11). It sorts the documents by their number of distinct terms and cuts them into 14 bins of 100. Comparing the bins of the 1,612 relevant (query, document) pairs with the bins of the top 10 documents retrieved by lnc.ltc for every query gives the left panel below.

{{figure: cranfield-length-bins.svg | The share of relevant documents (circles, solid) and of retrieved documents (squares, dashed) in each of 14 length bins of Cranfield, from the 100 shortest documents to the 100 longest. Left: notice that cosine normalization retrieves the shortest documents nearly twice as often as they are relevant, 11.5% against 6.6% in the first bin, and the longest about half as often, 4.4% against 8.3%. Right: pivoted cosine normalization with slope 0.5 reverses the gaps at both ends. The longest bin now gets 12.9% of retrievals against 8.3% of relevant documents, an overshoot like the one Singhal and colleagues saw for the longest TREC documents.}}

The pattern found on TREC appears here too: cosine normalization favors the shortest documents and neglects the longest. Pivoting changes the pattern, but buys much less effectiveness than on TREC. The script measures [[mean-average-precision|mean average precision]] over the top 1,000 documents, with the pivot at the mean lnc vector length, 9.31:

- **Tuned and tested on different queries.** Choosing the slope on the odd-numbered queries (the best was 0.50) and testing on the even-numbered ones raised mean average precision from 0.294 to 0.297, about 1%.
- **Tuned and tested on the same queries.** Over all 225 queries, the best slope, 0.60, gave 0.306 against 0.294, about 4%, but that figure tunes and tests on the same queries.
- **Pivoted unique.** Tuned the same way (slope 0.30, on the odd-numbered queries), it scored 0.292 on the even-numbered ones, slightly below cosine's 0.294.

The slope with the best mean average precision does not bring the longest bin closest to its share of relevant documents. At slope 0.7, whose bins the script also prints, the longest bin gets 8.7% of retrievals against 8.3% of relevant documents; at 0.5 it gets 12.9%. The figure shows retrieval in the top 10 and the measure counts the top 1,000, so the two need not agree.

The gain is much smaller than on TREC. A likely reason, which this experiment does not test, is that Cranfield's documents span a narrow range of lengths, from 26 to 131.5 distinct terms at the bin medians, so there is less length bias to correct. On TREC disks one and two, read from the axis of Singhal, Buckley and Mitra's Figure 1, the bin medians run from a few hundred bytes to more than 100 kilobytes. The units differ, distinct terms against bytes, and distinct terms grow more slowly than bytes, so the comparison is rough: about fivefold against several hundredfold. On that reading, how much a length correction helps depends on how varied the collection's lengths are.

## Terms used on this page

- **Weighting scheme**: the choice of term frequency, document frequency and normalization components for document vectors and for query vectors.
- **SMART notation**: a six-letter name `ddd.qqq` for a weighting scheme, three letters for the documents and three for the query.
- **Sublinear (logarithmic) term frequency** $\mathit{wf}_{t,d}$: $1 + \log_{10} \mathit{tf}_{t,d}$ for a term that occurs, 0 otherwise.
- **Maximum term frequency normalization** $\mathit{ntf}_{t,d}$: a count divided by the largest count in the same document, smoothed by $a$; **augmented term frequency** is the case $a = 0.5$.
- **Probabilistic IDF**: $\max(0, \log((N - \mathit{df})/\mathit{df}))$, the p of the notation.
- **Normalization factor**: the quantity a document's weights are divided by; for cosine normalization, the length of its weight vector (the cosine factor).
- **Pivot** $p$ and **slope** $s$: the length at which pivoted normalization leaves the factor unchanged, and the gradient of the pivoted factor against the old one.
- **Pivoted unique normalization**: pivoted normalization of the number of distinct terms in a document, the u of the notation, used with the L term frequency in Lnu weighting.
- **Length bin**: one of the equal-sized groups of documents, sorted by length, over which the probabilities of relevance and of retrieval are compared.
- **Average precision**: the mean of the precision values at the rank of each relevant document retrieved; its mean over queries is mean average precision.

## Worked problems

Problem 1 is adapted from Manning, Raghavan and Schütze (2008), Exercise 6.19, with new numbers. Problems 2 and 3 are posed on the running example, and their numbers are computed by `tools/experiments/vsm/running_example.py`.

**Problem 1 (lnc.ltn on one document).** Compute the score of the document *wind turbines and offshore wind farms* for the query `wind turbines`. Use logarithmic term frequency for both, IDF for the query only, and cosine normalization for the document only, and treat *and* as a stop word. The collection has $N = 5{,}000{,}000$ documents, and the document frequencies are 20,000 for *wind*, 5,000 for *turbines*, 50,000 for *offshore* and 100,000 for *farms*.

*Solution.* The score is 2.83. The scheme is lnc for the document and ltn for the query. The IDF values are $\log_{10}(5{,}000{,}000 / 20{,}000) = \log_{10} 250 \approx 2.398$ for *wind*, $\log_{10} 1{,}000 = 3$ for *turbines*, $\log_{10} 100 = 2$ for *offshore* and $\log_{10} 50 \approx 1.699$ for *farms*. Only the first two are used, since IDF applies to the query alone. Each query term occurs once, so its weight is $1 \times \mathit{idf}$. In the document, *wind* occurs twice and the other three terms once.

| Term | Query: $\mathit{tf}$ | Query: $1 + \log \mathit{tf}$ | IDF | Query weight | Document: $\mathit{tf}$ | Document: $1 + \log \mathit{tf}$ | Document: normalized | Product |
|---|---|---|---|---|---|---|---|---|
| wind | 1 | 1 | 2.398 | 2.398 | 2 | 1.301 | 0.601 | 1.440 |
| turbines | 1 | 1 | 3 | 3 | 1 | 1 | 0.462 | 1.385 |
| offshore | 0 | 0 | 2 | 0 | 1 | 1 | 0.462 | 0 |
| farms | 0 | 0 | 1.699 | 0 | 1 | 1 | 0.462 | 0 |

The document's length is $\sqrt{1.301^2 + 1^2 + 1^2 + 1^2} = \sqrt{4.693} \approx 2.166$, which gives the normalized weights $1.301/2.166 = 0.601$ and $1/2.166 = 0.462$. The score is the sum of the products, $1.440 + 1.385 = 2.825 \approx 2.83$ (from unrounded values). It is not a cosine, and it exceeds 1, because the query is left unnormalized. Dividing by the query's length, $\sqrt{2.398^2 + 3^2} \approx 3.841$, would give the cosine 0.736 without changing any ranking, since every document's score would be divided by the same number. *Offshore* and *farms* contribute nothing to the dot product, since the query does not contain them, but they lengthen the document vector and so lower the other two weights: the same document without them, *wind turbines wind*, has length 1.641 and would score 3.729.

**Problem 2 (the other two documents).** Score the car review $d_2$ and the car-loan page $d_4$ of the running example under lnc.ltc for `best car insurance`.

*Solution.* The scores are 0.455 for $d_2$ and 0.339 for $d_4$. The query's ltc weights are 0.358 for *best* and *car* and 0.862 for *insurance*, as in the running example's lnc.ltc section. For $d_2$ (*auto* 1, *best* 2, *car* 5) the length is $\sqrt{1^2 + 1.301^2 + 1.699^2} = \sqrt{5.579} \approx 2.362$:

| Term | $d_2$: $\mathit{tf}$ | $1 + \log \mathit{tf}$ | normalized (÷ 2.362) | query ltc | product |
|---|---|---|---|---|---|
| auto | 1 | 1.000 | 0.423 | 0 | 0 |
| best | 2 | 1.301 | 0.551 | 0.358 | 0.197 |
| car | 5 | 1.699 | 0.719 | 0.358 | 0.257 |
| insurance | 0 | 0 | 0 | 0.862 | 0 |

The score is $0.197 + 0.257 = 0.455$ from unrounded values. For $d_4$ (*best* 2, *car* 3, *loan* 4, *rate* 3) the length is $\sqrt{1.301^2 + 1.477^2 + 1.602^2 + 1.477^2} = \sqrt{8.623} \approx 2.937$:

| Term | $d_4$: $\mathit{tf}$ | $1 + \log \mathit{tf}$ | normalized (÷ 2.937) | query ltc | product |
|---|---|---|---|---|---|
| best | 2 | 1.301 | 0.443 | 0.358 | 0.159 |
| car | 3 | 1.477 | 0.503 | 0.358 | 0.180 |
| insurance | 0 | 0 | 0 | 0.862 | 0 |
| loan | 4 | 1.602 | 0.546 | 0 | 0 |
| rate | 3 | 1.477 | 0.503 | 0 | 0 |

The score is $0.159 + 0.180 = 0.339$. Both documents miss *insurance*, the query's heaviest term, which is why both fall below $d_3$ (0.670) and $d_1$ (0.705). Together with those two, these are the lnc.ltc row of the eight-scheme table.

**Problem 3 (pivoting the running example).** Apply pivoted normalization to the lnc.ltc scores of the running example, with the pivot at the mean lnc length and slopes 0.75 and 0.5. Find the scores and rankings, and the slope at which $d_1$ and $d_3$ tie.

*Solution.* Both slopes move $d_3$ ahead of $d_1$, and the two tie at $s = 0.821$. The lnc lengths are 1.732, 2.362, 2.208 and 2.937, with mean $p = 2.310$. Before any normalization, the dot product of each document's $1 + \log \mathit{tf}$ weights with the query's ltc weights is

- $d_1$: $1 \times 0.358 + 1 \times 0.862 = 1.220$;
- $d_2$: $1.301 \times 0.358 + 1.699 \times 0.358 = 1.074$;
- $d_3$: $1 \times 0.358 + 1.301 \times 0.862 = 1.480$;
- $d_4$: $1.301 \times 0.358 + 1.477 \times 0.358 = 0.994$.

Cosine normalization divides each by the document's length. Pivoted normalization divides by $(1 - s)\,p + s \times \text{length}$:

| Document | Length | Cosine score ($s = 1$) | Divisor, $s = 0.75$ | Score | Divisor, $s = 0.5$ | Score |
|---|---|---|---|---|---|---|
| $d_1$ | 1.732 | 0.705 | 0.577 + 1.299 = 1.876 | 0.650 | 1.155 + 0.866 = 2.021 | 0.604 |
| $d_2$ | 2.362 | 0.455 | 2.349 | 0.457 | 2.336 | 0.460 |
| $d_3$ | 2.208 | 0.670 | 2.233 | 0.663 | 2.259 | 0.655 |
| $d_4$ | 2.937 | 0.339 | 2.780 | 0.358 | 2.623 | 0.379 |

The cosine ranking is $d_1$, $d_3$, $d_2$, $d_4$, and both pivoted rankings are $d_3$, $d_1$, $d_2$, $d_4$. The headline is the shortest document, well below the pivot, so its divisor rises most and its score falls from 0.705 to 0.650 at $s = 0.75$. The longest document, $d_4$, is the only one whose score rises appreciably.

For the tie, write $n_1 = 1.220$ and $n_3 = 1.480$ for the two dot products and $\ell_1$, $\ell_3$ for the lengths. The scores are equal when $n_1 \big((1 - s)p + s\ell_3\big) = n_3 \big((1 - s)p + s\ell_1\big)$, that is, when

$$\frac{1 - s}{s} = \frac{n_1 \ell_3 - n_3 \ell_1}{p\,(n_3 - n_1)} = \frac{2.694 - 2.563}{2.310 \times 0.260} \approx 0.218,$$

so $s = 1/1.218 \approx 0.821$ (from unrounded values). The equation is linear in $s$, so it has one solution, and for any slope below it the page with two occurrences of *insurance* outranks the headline with one. Four documents cannot say which ranking is better. The example shows only what the slope controls: how much of a short document's advantage under cosine normalization is taken back.

## Each weight is a guess that relevance judgments test

Every component of a weighting scheme encodes a guess about what in a text signals relevance: that repeated occurrences are worth less and less, that a rare term says more than a common one, that a document's length should not count. A formula cannot settle how good a guess is; a collection's relevance judgments can, and how far their verdict travels to other collections has to be measured too. The logarithm keeps a hundred occurrences of *car* from outweighing a match on *insurance*, and the same few schemes did well on five of Salton and Buckley's six collections, but the sixth reversed their ranking. A pivoted slope learned on one TREC sub-collection came within 5% of the best slope on the others. The guess built into cosine normalization, that dividing by vector length gives documents of every length a fair chance of retrieval, failed when Singhal, Buckley and Mitra compared retrieval with TREC's judgments: short documents were retrieved more often than they were relevant, and long ones less often. Their correction gained 10.7% on TREC with a slope learned on other queries, and about 1% on held-out Cranfield queries, whose lengths vary far less (a likely reason that the Cranfield experiment does not test).

[[term-weighting-constraints|Constraints on Term Weighting]] states formal conditions that a scoring function should meet on any collection and checks the schemes of this article against them, including a cap that one of them places on the pivoted slope. [[okapi-bm25|Okapi BM25]] derives a saturating term frequency from a probabilistic model and uses a length factor of the same form as the pivoted one, its two ends motivated by the model and its parameter $b$ set on test collections. [[computing-vector-scores|Computing Vector Scores]] shows how a scheme such as lnc.btn is evaluated efficiently over an inverted index. [[learned-sparse-retrieval|Learned Sparse Retrieval]] keeps the inverted index and a weight for each vocabulary term, but a model trained on relevance data sets the weights, and may add terms the text lacks, in place of a formula built from these components.

## References

- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §6.3.2 (Example 6.4), §6.4 (Equations 6.13 to 6.16, Figures 6.15 to 6.17), §6.5 and Exercise 6.19. Cambridge University Press. Online edition (2009); section, equation, figure and exercise numbers follow it.
- Salton, G., and Buckley, C. (1988). Term-weighting approaches in automatic text retrieval. *Information Processing and Management*, 24(5), 513–523.
- Singhal, A., Buckley, C., and Mitra, M. (1996). Pivoted document length normalization. In *Proceedings of SIGIR 1996*, 21–29.
