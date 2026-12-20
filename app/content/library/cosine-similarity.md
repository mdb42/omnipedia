---
title: Cosine Similarity
summary: Comparing term-weight vectors by the angle between them, on the four-document running example and the query best car insurance. Why Euclidean distance fails for documents of different lengths; the dot product, length normalization and a proof that the ratio is a cosine in any dimension; where the measure came from, and the 1975 paper that does not exist; the running example scored, with a weighting demo; cosine, dot product and distance compared without normalization, and one coordinate that turns a dot-product ranking into a distance ranking; three novels compared and queried; random directions in many dimensions; related terms the measure cannot see. Worked problems normalize and rank three documents.
tags: information retrieval, vector space model, cosine similarity, ranking
parent: vector-space-model
---

Cosine similarity scores two term-weight vectors by the cosine of their angle: their dot product divided by both lengths. The Cauchy–Schwarz inequality keeps it between −1 and 1 in any dimension, and TF-IDF weights keep it at 0 or above. A document appended to itself keeps every cosine. For a fixed query, cosine, dot product and distance rank alike when all document vectors have one length; one added coordinate turns a dot-product ranking into a distance ranking. On the running example with TF-IDF weights, the cosine ranks the short headline first (0.686), where the dot product ranks it third. Random directions in $m$ dimensions have cosines of mean 0 and variance $1/m$. Limits: the cosine discards length even where length bears on relevance, and treats all terms as unrelated.

A short headline about car insurance rates is the best match among four small documents for the query `best car insurance`, and a sum of TF-IDF weights ranks it last. [[tf-idf|TF-IDF Weighting]] builds the four documents and their weights: the headline $d_1$, a car review $d_2$ that repeats *car*, an auto-insurance page $d_3$ that never says *car*, and a page about car loans $d_4$. Every count in the headline is 1, so it cannot compete with longer documents that repeat their words. Now append a copy of any document to itself. The new document says the same things in the same proportions, but every term frequency has doubled, and so has every weight. A score that treats the two versions as different documents is measuring how much text there is, not what it says.

**Cosine similarity** answers this by comparing the directions of vectors instead of their sizes. Each document and the query become vectors of term weights, and two vectors are scored by the cosine of the angle between them. Doubling a vector does not change its direction, so the doubled document scores exactly what the original does. Manning, Raghavan and Schütze (2008, §6.3.1, p. 121) call it the standard way of quantifying the similarity between two documents, and with the query treated as a very short document it scores documents for a query (§6.3.2, p. 124). The same measure compares documents with each other, for finding similar documents and for clustering.

This page assumes the TF-IDF weights and the four-document running example of [[tf-idf|TF-IDF Weighting]]. It is the home of cosine similarity, length normalization, and the relations among cosine, dot product and Euclidean distance for term vectors; [[similarity-measures-for-embeddings|Similarity Measures for Embeddings]] builds on them for learned vectors. It follows Manning, Raghavan and Schütze (2008, §6.3, with Exercises 6.15 to 6.18), with Dubin (2004) for the history of the measure. Every number on the running example is computed by `tools/experiments/vsm/running_example.py`, which `check_demo.py` compares with the demo; the simulation of random directions is `tools/experiments/vsm/high_dimensions.py` (seeds 790 to 819), and the figure comes from `tools/figures/cosine-similarity.py`.

## Documents and queries as vectors in term space

A document becomes a vector by giving it one coordinate for every term of the vocabulary. Fix a vocabulary of $M$ terms. Document $d$ becomes the vector $\vec{V}(d)$, whose component for term $t$ is a weight: usually the [[tf-idf|TF-IDF]] weight of $t$ in $d$, and 0 when $t$ does not occur. Manning, Raghavan and Schütze (2008, §6.3.1, p. 120) note that the particular weighting scheme is immaterial to what follows, and every result on this page holds for any weights. A collection of $N$ documents is then an $M \times N$ **term-document matrix**, one column per document (p. 123).

The matrix is very sparse, because each document contains a tiny fraction of the vocabulary. A search engine therefore does not store it as a matrix. The [[inverted-index|inverted index]] stores the same nonzero entries, organized by row. [[learned-sparse-retrieval|Learned sparse retrieval]] keeps this representation and this index, and lets a trained model set the weights and add terms the text lacks.

A query becomes a vector in the same way. The query `jealous gossip` has nonzero components for *jealous* and *gossip* and zeros elsewhere. Manning, Raghavan and Schütze (§6.3.2, p. 123) call this view of queries the more compelling reason to represent documents as vectors: once queries and documents live in one space, a single measure can compare any pair of them.

In the running example of [[tf-idf|TF-IDF Weighting]], the vocabulary has six terms (*auto*, *best*, *car*, *insurance*, *loan*, *rate*), so every document and the query `best car insurance` are vectors with six components. The columns of that page's TF-IDF matrix are the document vectors. The car-insurance headline $d_1$, for example, is $(0, 0, 0.125, 0.301, 0, 0.301)$.

With documents as points in a space, the obvious way to compare two of them is by how far apart they are. For documents of different lengths that fails.

## Why distance fails and angle works

Euclidean distance, the natural measure of difference between two points, penalizes a document for being long. Manning, Raghavan and Schütze (2008, §6.3.1, p. 121) name the drawback: two documents with very similar content can be far apart simply because one is much longer than the other, since the relative distributions of terms can be identical while the absolute frequencies of one are far larger. Consider two terms, a query $q = (1, 1)$, a document $d = (3, 1)$, and the doubled document $d' = (6, 2)$:

| | Euclidean distance from $q$ | Cosine similarity with $q$ |
|---|---|---|
| $d = (3, 1)$ | 2.00 | 0.894 |
| $d' = (6, 2)$ | 5.10 | 0.894 |

{{figure: angle-and-distance.svg | Left: the query q, the document d and its doubled copy d' as vectors in a space of two terms. Notice that the dotted Euclidean distances from q differ, 2.00 to d and 5.10 to d', but the angle θ between q and either document is the same. Right: after each vector is divided by its length, d and d' land on the same point of the unit circle, and the distance between the normalized vectors, 0.460, depends only on θ.}}

By distance, the doubled document is much less similar to the query, although it says exactly what $d$ says. By angle, the two are identical, because the angle depends only on the proportions among the terms. Longer documents have larger term frequencies whether or not they are more relevant, so distance would rank them lower for their length alone.

The penalty also runs the other way: distance rewards documents for being short. A query vector is short, with a few small weights, so any document near the origin is close to it, whether or not it shares a term. An empty document, the zero vector, is at distance $\lvert \vec{q} \rvert$ from every query. On the running example, scored below, the empty document would come second.

## The cosine measure: dot product divided by lengths

The cosine measure multiplies two vectors component by component, adds, and then divides out their lengths, so that only their directions remain. The **dot product** of two vectors is the sum of the products of their components,

$$\vec{V}(d_1) \cdot \vec{V}(d_2) = \sum_{t} V_t(d_1)\, V_t(d_2).$$

It is large when the two vectors give large weights to the same terms, and it also grows with the vectors' lengths. Dividing by both lengths removes the second effect and gives the **cosine similarity** of the two vectors (Manning, Raghavan and Schütze, 2008, §6.3.1, Equation 6.10, p. 121):

$$\text{sim}(d_1, d_2) = \cos\theta = \frac{\vec{V}(d_1) \cdot \vec{V}(d_2)}{\lvert \vec{V}(d_1) \rvert \, \lvert \vec{V}(d_2) \rvert},$$

where $\lvert \vec{V} \rvert = \sqrt{\sum_t V_t^2}$ is the **Euclidean length** of a vector and $\theta$ is the angle between the two vectors. In words: the cosine is the overlap of the two vectors' weights, measured as if each vector had length 1. With nonnegative weights, as TF-IDF weights are, the cosine runs from 0, when the vectors share no term and stand at right angles, to 1, when they point in the same direction.

That the ratio deserves the name cosine needs a proof, because in a space of thousands of dimensions nobody can draw the angle.

**Why the ratio is a cosine in two dimensions.** Write each vector by its length and direction: $\vec{a} = \lvert \vec{a} \rvert (\cos\alpha, \sin\alpha)$ and $\vec{b} = \lvert \vec{b} \rvert (\cos\beta, \sin\beta)$. Then

$$\vec{a} \cdot \vec{b} = \lvert \vec{a} \rvert \lvert \vec{b} \rvert (\cos\alpha \cos\beta + \sin\alpha \sin\beta) = \lvert \vec{a} \rvert \lvert \vec{b} \rvert \cos(\alpha - \beta),$$

by the angle-difference identity, and $\alpha - \beta$ is the angle between the vectors.

In the $M$-dimensional term space there are no angles $\alpha$ and $\beta$ to write down, so the argument takes two other steps. The first shows that the ratio always lies between $-1$ and $1$, so that it is the cosine of some angle. The second shows that this angle is the one at the origin of the triangle the two vectors form.

**Step 1 (the Cauchy–Schwarz inequality).** For any vectors $\vec{a}$ and $\vec{b}$, $\lvert \vec{a} \cdot \vec{b} \rvert \le \lvert \vec{a} \rvert \lvert \vec{b} \rvert$. If $\vec{b}$ is the zero vector both sides are 0. Otherwise, for any real number $\lambda$ the squared length of $\vec{a} - \lambda \vec{b}$ is not negative:

$$0 \le (\vec{a} - \lambda\vec{b}) \cdot (\vec{a} - \lambda\vec{b}) = \lvert \vec{a} \rvert^2 - 2\lambda\, \vec{a} \cdot \vec{b} + \lambda^2 \lvert \vec{b} \rvert^2.$$

Choose $\lambda = \vec{a} \cdot \vec{b} / \lvert \vec{b} \rvert^2$. The right-hand side becomes $\lvert \vec{a} \rvert^2 - (\vec{a} \cdot \vec{b})^2 / \lvert \vec{b} \rvert^2$, so $(\vec{a} \cdot \vec{b})^2 \le \lvert \vec{a} \rvert^2 \lvert \vec{b} \rvert^2$, and taking square roots gives the inequality. For nonzero vectors the ratio $\vec{a} \cdot \vec{b} / (\lvert \vec{a} \rvert \lvert \vec{b} \rvert)$ therefore lies in $[-1, 1]$, and exactly one angle $\theta$ between 0 and 180 degrees has it as its cosine. This step is also what guarantees that a cosine score never exceeds 1.

**Step 2 (the law of cosines).** The points $\vec{0}$, $\vec{a}$ and $\vec{b}$ are the corners of a triangle with sides of length $\lvert \vec{a} \rvert$, $\lvert \vec{b} \rvert$ and $\lvert \vec{a} - \vec{b} \rvert$. Three points always lie in a plane, whatever the dimension of the space around them, so the law of cosines of plane geometry applies to this triangle. With $\varphi$ the angle at the corner $\vec{0}$, it says $\lvert \vec{a} - \vec{b} \rvert^2 = \lvert \vec{a} \rvert^2 + \lvert \vec{b} \rvert^2 - 2 \lvert \vec{a} \rvert \lvert \vec{b} \rvert \cos\varphi$. Expanding the same squared length as a dot product, in any number of dimensions,

$$\lvert \vec{a} - \vec{b} \rvert^2 = (\vec{a} - \vec{b}) \cdot (\vec{a} - \vec{b}) = \lvert \vec{a} \rvert^2 + \lvert \vec{b} \rvert^2 - 2\, \vec{a} \cdot \vec{b}.$$

Comparing the two expressions gives $\vec{a} \cdot \vec{b} = \lvert \vec{a} \rvert \lvert \vec{b} \rvert \cos\varphi$. So the angle $\theta$ of step 1 is $\varphi$, the angle between the two vectors in the plane they span. (If one vector is a multiple of the other the triangle is flat, $\varphi$ is 0 or 180 degrees, and the two expressions still agree.)

**Check on the figure's example.** Here $q \cdot d = 1 \times 3 + 1 \times 1 = 4$, $\lvert q \rvert = \sqrt{2}$ and $\lvert d \rvert = \sqrt{10}$, so $\cos\theta = 4 / \sqrt{20} \approx 0.894$, an angle of about 26.6 degrees. For $d'$ the dot product doubles to 8 and the length doubles to $\sqrt{40}$, so the ratio does not change. The same cancellation happens for any positive factor: multiplying a vector by $k$ multiplies both its dot products and its length by $k$.

The division is **length normalization**. It is often done once, in advance, by scaling every vector to length 1. For the unit vectors $\vec{v}(d) = \vec{V}(d) / \lvert \vec{V}(d) \rvert$, the cosine is simply the dot product, $\text{sim}(d_1, d_2) = \vec{v}(d_1) \cdot \vec{v}(d_2)$ (Manning, Raghavan and Schütze, 2008, Equation 6.11, p. 122). The scoring algorithm of their §6.3.3 (pp. 124–125) keeps an array of document lengths, computed before any query arrives, so that query-time scoring only multiplies, adds and divides; [[computing-vector-scores|Computing Vector Scores]] develops it.

### Distance between unit vectors

Distance between unit vectors carries the same information as the cosine. The failure of distance came from comparing vectors of different lengths, and once every vector has length 1 the two measures agree. Manning, Raghavan and Schütze (2008, Exercise 6.18, p. 131) ask for this equivalence; the proof is short.

**Proposition.** For unit vectors $\vec{v}_1$ and $\vec{v}_2$ at angle $\theta$, $\lvert \vec{v}_1 - \vec{v}_2 \rvert^2 = 2(1 - \cos\theta)$.

**Proof.** Expand the squared distance as a dot product of the difference with itself:

$$\lvert \vec{v}_1 - \vec{v}_2 \rvert^2 = (\vec{v}_1 - \vec{v}_2) \cdot (\vec{v}_1 - \vec{v}_2) = \vec{v}_1 \cdot \vec{v}_1 - 2\, \vec{v}_1 \cdot \vec{v}_2 + \vec{v}_2 \cdot \vec{v}_2.$$

Each vector has length 1, so $\vec{v}_1 \cdot \vec{v}_1 = \vec{v}_2 \cdot \vec{v}_2 = 1$, and $\vec{v}_1 \cdot \vec{v}_2 = \cos\theta$. Substituting gives $2(1 - \cos\theta)$. $\blacksquare$

The right-hand side decreases as $\cos\theta$ increases, so ranking by cosine is the same as ranking by Euclidean distance between the normalized vectors. In the figure, $\sqrt{2(1 - 0.894)} \approx 0.460$, the chord between the two points on the unit circle. An index built to find nearest points by Euclidean distance can therefore serve a cosine ranking, once the vectors are normalized.

## Where the measure came from, and the paper that does not exist

The cosine was a working tool of retrieval systems more than a decade before Salton called the vector space a model of retrieval, and a paper often cited for that model was never written. Dubin (2004) traces both through Gerard Salton's publications.

The measure appears early. In a 1963 article in the *Journal of the ACM*, Salton described "associative document retrieval techniques": extracting words from machine-readable texts and computing measures of association between terms, between documents, and between documents and queries. Dubin finds word frequencies already written in matrix and vector notation there, with "the cosine of angles between vectors recommended as a measure of association" (Dubin, 2004, p. 752). The earliest descriptions of Salton's SMART system, from 1965, show the same extraction and association procedures at the center of its design (p. 752). In Dubin's reading, the vectors of these papers were models of the computations a system performed, not models of documents, terms or queries (pp. 752–754).

The citation is the puzzle. Many authors credit the vector space model to an overview titled "A vector space model for information retrieval", placed in 1975 in either the *Journal of the American Society for Information Science* or the *Communications of the ACM*. Dubin shows that no such article was published (p. 749). The citations usually confuse two real 1975 articles, Salton, Yang and Yu (1975) in the first journal and Salton, Wong and Yang (1975), "A vector space model for automatic indexing", in the second. Neither is an overview of the vector space as a model of retrieval (p. 749). Both present a theory of indexing, the term discrimination model, which ranks candidate index terms by how much they lower the average similarity between documents when they are included (pp. 754–755). Dubin argues that vectors are not essential to that theory, and that the CACM title and a figure of documents as vectors in a three-dimensional term space, which both articles share, made a lasting impression on readers (pp. 754–755). By his reading, the first time Salton seems to have referred to the vector space as a model of retrieval in print is a 1979 article in the *Journal of Documentation* (p. 755). Some of Salton's own colleagues cited the phantom paper, including in articles on which Salton is listed as a coauthor, published close to or shortly after his death (p. 749).

The order matters for reading the model. On Dubin's account the cosine came first, as one of the computations Salton's systems performed, and the vector space came later as an economical way to explain such computations (p. 755). The sections below give the geometry's justification of the measure, and [[vector-space-model-limits|Strengths and Limits of the Vector Space Model]] takes up what the model never supplied: a theory of why angle should track relevance.

## The running example scored with cosine normalization

On the running example of [[tf-idf|TF-IDF Weighting]], cosine normalization puts the headline first. Its four documents are the headline $d_1$ (*car insurance rates*), the car review $d_2$, the auto-insurance page $d_3$ and the car-loan page $d_4$; a reader looking for car insurance wants $d_1$ and $d_3$. Score them for `best car insurance` with TF-IDF weights on both sides and cosine normalization of both, the scheme written ntc.ntc in the SMART notation of [[tf-idf-variants|Variants of TF-IDF Weighting]] (natural term frequency, IDF, cosine normalization, for documents and then the query).

The query's TF-IDF vector has weights 0.125 for *best* and *car* and 0.301 for *insurance*. Its length is $\sqrt{0.125^2 + 0.125^2 + 0.301^2} \approx 0.349$. Each document's length is the square root of the sum of its squared TF-IDF weights. For $d_1$ that is $\sqrt{0.125^2 + 0.301^2 + 0.301^2} \approx 0.444$. The table below gives each document's dot product with the query, its length and its cosine.

| Document | Dot product with query | Length | Cosine |
|---|---|---|---|
| $d_1$ | 0.125 × 0.125 + 0.301 × 0.301 = 0.106 | 0.444 | 0.106 / (0.444 × 0.349) = 0.686 |
| $d_2$ | 0.250 × 0.125 + 0.625 × 0.125 = 0.109 | 0.737 | 0.425 |
| $d_3$ | 0.125 × 0.125 + 0.602 × 0.301 = 0.197 | 1.093 | 0.516 |
| $d_4$ | 0.250 × 0.125 + 0.375 × 0.125 = 0.078 | 2.611 | 0.086 |

All values are rounded to three decimals and computed without intermediate rounding. The cosine ranks $d_1$, $d_3$, $d_2$, $d_4$: the two documents a reader wants come first, which neither the overlap score nor the TF-IDF sum of [[tf-idf|TF-IDF Weighting]] achieves.

The unnormalized dot products in the second column rank $d_3$ first and $d_1$ third, below the car review. Normalization moves $d_1$ up because of where each document's length lies:

- **The headline's length is mostly on the query.** Two of its three terms are query terms, one of them *insurance*, which carries most of the query's weight.
- **The car review's length is mostly elsewhere.** Its weight is on *car* and *auto*, which the query weights lightly or not at all, and none of it is on *insurance*.
- **The car-loan page's length is almost all elsewhere.** Most of $d_4$'s length is the weight 2.408 on *loan*, a term the query does not contain.

Normalized to unit length, the vectors are:

| Term | $d_1$ | $d_2$ | $d_3$ | $d_4$ | query |
|---|---|---|---|---|---|
| auto | 0 | 0.408 | 0.827 | 0 | 0 |
| best | 0 | 0.339 | 0.114 | 0.096 | 0.358 |
| car | 0.282 | 0.848 | 0 | 0.144 | 0.358 |
| insurance | 0.678 | 0 | 0.551 | 0 | 0.862 |
| loan | 0 | 0 | 0 | 0.922 | 0 |
| rate | 0.678 | 0 | 0 | 0.346 | 0 |

Each cosine is now the dot product of a document column with the query column. For $d_1$, $0.282 \times 0.358 + 0.678 \times 0.862 \approx 0.686$, as before.

**Example (the headline doubled).** Doubling every count in $d_1$ doubles its dot product with the query, from 0.106 to 0.212, and leaves its cosine at 0.686. Its Euclidean distance from the query grows from 0.326 to 0.696, so by distance the doubled headline would fall from first place to second, behind the car review at 0.668.

Euclidean distance ranks the four documents by their lengths. Between the unnormalized TF-IDF vectors and the query, the distances are 0.326 for $d_1$, 0.668 for $d_2$, 0.960 for $d_3$ and 2.605 for $d_4$, exactly the order of the documents' lengths. An empty document would be at distance 0.349, closer to the query than every document except $d_1$, although it shares nothing with it. Between the normalized vectors, the distances are 0.793, 1.073, 0.984 and 1.352. Each is $\sqrt{2(1 - \cos\theta)}$ for the cosine above, as the proposition on unit vectors says, and they give the same ranking as the cosine.

The demo below scores the same collection and lets every part of it be changed: the text of each document, the query, and the weighting scheme on each side.

{{demo: vsm-weights | The running example scored live. Edit any document or the query and choose a SMART weighting scheme for documents and for the query; the bars rank the documents by score, and the table gives each term's document frequency and every weight. Text is lowercased and split into runs of letters and digits, a short stop list is removed, and a final s is stripped from words of four or more letters that do not end in ss, so rates becomes rate. With the defaults, ntc on both sides, the scores are the cosines of the table above. Changing the query to auto insurance puts the auto-insurance page first. With the default schemes, adding car to the auto-insurance page gives it no credit for car: car then occurs in all four documents, so its IDF, and its weight everywhere, becomes 0.}}

The dot products and the two lists of distances gave three different orders for the same four documents, which raises the question of when the three measures agree.

## When cosine, dot product and distance agree

For a fixed query, the dot product ranks documents by cosine times document length, and Euclidean distance ranks them by dot product minus half the squared length. The three orders therefore agree when all document vectors have the same length and can differ otherwise.

**The formal version.** By the result on the cosine measure, $\vec{q} \cdot \vec{d} = \lvert \vec{q} \rvert \lvert \vec{d} \rvert \cos\theta$. The query's length is the same for every document, so ranking by dot product is ranking by $\lvert \vec{d} \rvert \cos\theta$. For the distance, expand the square:

$$\lvert \vec{q} - \vec{d} \rvert^2 = \lvert \vec{q} \rvert^2 + \lvert \vec{d} \rvert^2 - 2\, \vec{q} \cdot \vec{d}.$$

Again $\lvert \vec{q} \rvert^2$ is common to all documents, so ranking by increasing distance is ranking by decreasing $\vec{q} \cdot \vec{d} - \tfrac{1}{2}\lvert \vec{d} \rvert^2$. Each measure treats length differently: the cosine ignores it, the dot product rewards it, and distance penalizes it. If every document vector has the same length $L$, then $\lvert \vec{d} \rvert \cos\theta$ is $\cos\theta$ multiplied by the constant $L$, and $\vec{q} \cdot \vec{d} - \tfrac{1}{2}L^2$ is the dot product less a constant, so all three orders are the same. The proposition on unit vectors is the case $L = 1$. The query never needs normalizing for this.

**Check on the running example.** The table uses the unnormalized TF-IDF vectors of the four documents, with $\lvert \vec{q} \rvert = 0.349$:

| Document | $\cos\theta$ | $\lvert \vec{d} \rvert$ | $\lvert \vec{d} \rvert \cos\theta$ | $\vec{q} \cdot \vec{d}$ | $\vec{q} \cdot \vec{d} - \tfrac{1}{2}\lvert \vec{d} \rvert^2$ | Distance |
|---|---|---|---|---|---|---|
| $d_1$ | 0.686 | 0.444 | 0.304 | 0.106 | 0.008 | 0.326 |
| $d_2$ | 0.425 | 0.737 | 0.313 | 0.109 | −0.162 | 0.668 |
| $d_3$ | 0.516 | 1.093 | 0.564 | 0.197 | −0.400 | 0.960 |
| $d_4$ | 0.086 | 2.611 | 0.224 | 0.078 | −3.331 | 2.605 |

The three measures give three rankings:

- **Cosine:** $d_1$, $d_3$, $d_2$, $d_4$.
- **Dot product:** $d_3$, $d_2$, $d_1$, $d_4$. The fourth column is the dot product divided by $\lvert \vec{q} \rvert$, so it orders the documents the same way.
- **Distance:** $d_1$, $d_2$, $d_3$, $d_4$, the order of the lengths.

By dot product, one document outranks another exactly when its advantage in cosine exceeds its disadvantage in length. The headline's cosine is 1.329 times that of the auto-insurance page, but $d_3$ is 2.462 times as long, so the dot product puts $d_3$ ahead. A longer TF-IDF vector comes from repeated or rare words, so ranking by dot product favors documents that repeat their words, the flaw the overlap score showed on [[tf-idf|TF-IDF Weighting]].

Removing length entirely is not always right either, because length can carry information about relevance. Manning, Raghavan and Schütze (2008, §6.4.4, pp. 129–130) describe the pattern on a plot of the probability of relevance against document length: cosine normalization has a tendency to distort the computed relevance relative to the true relevance, at the expense of longer documents. [[tf-idf-variants|Variants of TF-IDF Weighting]] reports the measurements and the remedy, pivoted length normalization, which divides by a quantity that grows more slowly than the length and so leaves part of the length's effect in the score.

### One extra coordinate turns a dot-product ranking into a distance ranking

A ranking by dot product over vectors of unequal length can be handed to an index built to find nearest points by Euclidean distance, by adding one coordinate to every vector. Bachrach et al. (2014, §3, Theorem 1) give the reduction and its proof, for recommending items whose vectors are compared with a user's vector by dot product.

**Proposition.** Let $M$ be the largest length among the document vectors. Append to each document vector the coordinate $\sqrt{M^2 - \lvert \vec{d} \rvert^2}$, giving $\hat{d}$, and append 0 to the query, giving $\hat{q}$. Then the document nearest to $\hat{q}$ by Euclidean distance is the document with the largest dot product $\vec{q} \cdot \vec{d}$, and the whole order by distance is the order by dot product.

**Proof.** The new coordinate adds $M^2 - \lvert \vec{d} \rvert^2$ to the squared length of $\vec{d}$, so every $\hat{d}$ has length exactly $M$. The query's new coordinate is 0, so $\hat{q} \cdot \hat{d} = \vec{q} \cdot \vec{d}$ and $\lvert \hat{q} \rvert = \lvert \vec{q} \rvert$. Expanding the squared distance as in the formal version above gives $\lvert \hat{q} - \hat{d} \rvert^2 = \lvert \vec{q} \rvert^2 + M^2 - 2\, \vec{q} \cdot \vec{d}$. Only the last term depends on the document, so the distance decreases exactly as the dot product increases. $\blacksquare$

The proof is the equal-length case of the formal version above: the new coordinate gives every document vector the same length $M$, and with equal lengths distance and dot product agree. On the running example $M = 2.611$, the length of $d_4$. The appended coordinates are 2.573, 2.505, 2.372 and 0, and the distances from $\hat{q}$ are 2.594, 2.593, 2.559 and 2.605 for $d_1$ to $d_4$. Sorted, they give $d_3$, $d_2$, $d_1$, $d_4$, the dot-product order of the table. [[similarity-measures-for-embeddings|Similarity Measures for Embeddings]] proves the other reductions among dot product, distance and cosine, and what this one costs an approximate index.

## Comparing three novels

The cosine compares any two vectors, not only a query with a document, and Manning, Raghavan and Schütze (2008, §6.3.1, Example 6.3, pp. 122–123) use it to compare three novels: Jane Austen's *Sense and Sensibility* (SaS) and *Pride and Prejudice* (PaP), and Emily Brontë's *Wuthering Heights* (WH). Their Figure 6.12 gives the counts of three terms, *affection*, *jealous* and *gossip*. The table below adds a fourth, *wuthering*, which occurs only in WH. Real novels serve here where the four-document running example cannot, because their counts run into the hundreds:

| Term | SaS | PaP | WH |
|---|---|---|---|
| affection | 115 | 58 | 20 |
| jealous | 10 | 7 | 11 |
| gossip | 2 | 0 | 6 |
| wuthering | 0 | 0 | 38 |

The textbook normalizes the raw counts directly. Here, instead, each count is weighted with logarithmic term frequency, $1 + \log_{10} \mathit{tf}$ (defined in [[tf-idf-variants|Variants of TF-IDF Weighting]]), with no IDF, and each vector is normalized to unit length:

| Term | SaS | PaP | WH |
|---|---|---|---|
| affection | 0.789 | 0.832 | 0.524 |
| jealous | 0.515 | 0.555 | 0.465 |
| gossip | 0.335 | 0 | 0.405 |
| wuthering | 0 | 0 | 0.588 |

The cosine similarities are the dot products of the columns:

| Pair | Cosine |
|---|---|
| SaS and PaP | 0.942 |
| SaS and WH | 0.789 |
| PaP and WH | 0.694 |

The two Austen novels are the most similar pair, as a reader would expect.

Raw counts give a less balanced picture. With raw counts on the same four terms, the cosine is 0.999 for SaS and PaP, but only about 0.47 for each Austen novel with *Wuthering Heights*. (The textbook, with raw counts and only the first three terms, reports 0.999 and 0.888, p. 123.) The raw count of *affection*, 115 in SaS, sets nearly the whole direction of the vector. Any two documents that use *affection* heavily then point almost the same way, and *Wuthering Heights* points elsewhere mainly because of one term. A cosine compares the mix of weights in two vectors, so whatever sets the mix sets the result; dampening term frequency with the logarithm spreads the weight more evenly across terms.

Comparing documents with each other is the basis of a "more like this" feature, which Manning, Raghavan and Schütze describe as finding the documents with the highest dot products with a given document's unit vector (§6.3.1, p. 122), and of [[document-similarity|Finding Similar Documents]] and [[text-clustering|Text Clustering]]. The cosine is symmetric, $\text{sim}(a, b) = \text{sim}(b, a)$, so one computation serves both documents of a pair.

## Scoring a query against the novels

A query is scored against each novel in the same way as one novel against another. The query `jealous gossip`, with each term weighted 1, has the unit vector $(0, 1/\sqrt{2}, 1/\sqrt{2}, 0)$ over the four terms *affection*, *jealous*, *gossip* and *wuthering*. Its cosine with each novel is the sum of the novel's normalized *jealous* and *gossip* weights, divided by $\sqrt{2}$:

| Novel | Cosine with `jealous gossip` |
|---|---|
| WH | 0.615 |
| SaS | 0.601 |
| PaP | 0.393 |

*Wuthering Heights* ranks first, narrowly. Its normalized *gossip* weight is higher than that of *Sense and Sensibility*, although its normalized *jealous* weight is lower. *Pride and Prejudice* ranks last because it never uses *gossip*, although it does use *jealous*. Unlike a [[boolean-model|Boolean AND]], the cosine gives a document partial credit for matching one of the two terms; Manning, Raghavan and Schütze (§6.3.2, p. 124) note that a document may have a high cosine score for a query even if it does not contain all the query terms.

The weighting decides the order below the top. On raw counts of the three textbook terms, Manning, Raghavan and Schütze (§6.3.2, p. 123) score the same query at 0.509 for WH, 0.085 for PaP and 0.074 for SaS. *Pride and Prejudice*, which lacks *gossip*, comes second there. In both Austen vectors of their Figure 6.13, *affection* takes almost the whole unit length (0.996 and 0.993), and what little remains favors the *jealous* of *Pride and Prejudice* (0.120) over the *jealous* and *gossip* of *Sense and Sensibility* together (0.087 and 0.017). With logarithmic term frequency, SaS is second and close to WH.

**Example (normalizing the query does not change the ranking).** Dividing the query vector by its length divides every document's score by the same constant. With the query left as $(0, 1, 1, 0)$ the three scores are 0.870, 0.851 and 0.555 (from unrounded weights), each $\sqrt{2}$ times the value in the table, in the same order. The query is normalized so that the scores are true cosines, between 0 and 1.

**Example (a cosine is not a probability of relevance).** A cosine of 0.6 for one query and 0.3 for another does not mean the first result is twice as good, or even better. Each score is an angle to a different query vector, and nothing in the measure ties a given angle to a given degree of relevance: the cosine depends on how many terms the query has and how the weights spread across them. Scores order the documents for one query; they are not calibrated across queries.

## Cosines of random directions in many dimensions

What a given cosine is worth depends on the number of dimensions. The running example has six, and a real collection has one for every term of its vocabulary; Manning, Raghavan and Schütze (2008, §6.3.2, p. 124) speak of dot products in tens of thousands of dimensions. In a space of many dimensions, two directions chosen at random are nearly at right angles, and the typical size of their cosine is one over the square root of the dimension.

**Proposition.** Let $\vec{u}$ be a random unit vector in $m$ dimensions whose distribution is the same in every direction (rotating or reflecting the space does not change it), and let $\vec{v}$ be any fixed unit vector. Then the cosine $\vec{u} \cdot \vec{v}$ has mean 0 and variance exactly $1/m$.

**Proof.** Choose a rotation $T$ that carries $\vec{v}$ to the first coordinate direction $\vec{e}_1 = (1, 0, \dots, 0)$. Rotations preserve dot products, so $\vec{u} \cdot \vec{v} = (T\vec{u}) \cdot \vec{e}_1$, the first coordinate of $T\vec{u}$. By assumption $T\vec{u}$ has the same distribution as $\vec{u}$, so the cosine has the distribution of the first coordinate $u_1$. Reflecting the first axis sends $u_1$ to $-u_1$ without changing the distribution, so $u_1$ and $-u_1$ have the same mean, which must be 0. Exchanging two axes is also a reflection of the space, so every $u_i^2$ has the same mean. The squares add to 1 because $\vec{u}$ has length 1, so $m$ times that common mean is 1, and the mean of $u_1^2$ is $1/m$. With mean 0, that is the variance. $\blacksquare$

The standard deviation of the cosine is therefore $1/\sqrt{m}$. [[probability-inequalities|Chebyshev's inequality]] turns this into a bound on how often a random cosine is large: the probability that $\lvert \cos\theta \rvert \ge \varepsilon$ is at most $1/(m\varepsilon^2)$. In 1,000 dimensions a random direction has a cosine of 0.1 or more in size with probability at most 0.1, and in 10,000 dimensions at most 0.01. The bound is far from tight: in the simulation below, the largest share of such cosines in any run was 0.002 for 1,000 dimensions and none for 10,000.

A seeded simulation agrees with the proposition. For each dimension it draws 20,000 random directions (2,000 for the largest), 30 times over, and takes the standard deviation of their cosines with a fixed direction. It also places 1,000 random unit vectors and a random unit query, and divides the largest distance from the query by the smallest. Each entry is the median of the 30 runs:

| Dimensions $m$ | $1/\sqrt{m}$ | Standard deviation of the cosine | Largest distance ÷ smallest |
|---|---|---|---|
| 2 | 0.707 | 0.706 | |
| 6 | 0.408 | 0.408 | 6.46 [5.24, 8.13] |
| 100 | 0.100 | 0.100 | 1.39 [1.37, 1.43] |
| 1,000 | 0.032 | 0.032 | 1.11 [1.11, 1.11] |
| 10,000 | 0.010 | 0.010 | 1.03 [1.03, 1.03] |

The brackets in the last column are the quartiles over the 30 runs. The ratio for $m = 6$ varies widely from run to run and should be read as "about 6". (The ratio is left out for $m = 2$, where one of 1,000 points on a circle lies almost on top of the query and the ratio is in the hundreds.) The last column follows from the proposition together with the one on unit vectors. The distance between two unit vectors is $\sqrt{2(1 - \cos\theta)}$, so when every cosine is close to 0 every distance is close to $\sqrt{2}$, and the nearest and the farthest of the random points are almost equally far away.

Beyer, Goldstein, Ramakrishnan and Shaft (1999, §3.4, Theorem 1) prove a general form of this. Take a fixed number of points drawn independently from one distribution and a query drawn independently of them. If, for some fixed power $p$, the variance of the ratio of the $p$-th power of the distance to its mean tends to 0 as the dimension grows, then the probability that the farthest point is within a factor $1 + \varepsilon$ of the nearest tends to 1, for every $\varepsilon > 0$. The table's last column is a measurement of that convergence for uniformly random directions, not a proof of it. [[nearest-neighbor-search-in-high-dimensions|Nearest Neighbor Search in High Dimensions]] proves the theorem under the same hypotheses, with a bound for each dimension from Chebyshev's inequality.

Two consequences matter for term vectors.

- **The same cosine means different things in spaces of different dimension.** A cosine of 0.3 between random directions is unremarkable in six dimensions, where the standard deviation is 0.408. In 10,000 dimensions it is thirty standard deviations from the mean.
- **Term vectors are not random directions.** Their weights are never negative, so their cosines are never negative. Two documents that share no term have a cosine of exactly 0, and a pair's cosine is positive only through the terms the two share. The high dimension of the term space therefore shows up as sparsity and many exact zeros, not as small random cosines around zero. The proposition describes vectors spread evenly over all directions. It is the baseline against which cosines between dense learned vectors, which [[vector-space-model-limits|Strengths and Limits of the Vector Space Model]] names among the model's descendants, have to be read. [[limits-of-single-vector-retrieval|Limits of Single-Vector Retrieval]] writes BM25 as a dot product in the vocabulary's dimensions and bounds what compressing it into one dense vector loses.

## What the cosine cannot see: related terms

The cosine treats every term as its own axis, at right angles to every other, so it gives no credit for a related word; Dubin (2004, p. 755) dates Salton's first statement of this orthogonality assumption to 1979. In the running example, the auto-insurance page $d_3$ gets nothing for *auto*, although the query asks for *car*: its cosine of 0.516 comes entirely from *best* and *insurance*. A cosine can only compare proportions along the axes it is given, and if two axes stand for one idea, the measure splits that idea in two. The full treatment of this independence assumption, and of the methods that relax it, is in [[vector-space-model-limits|Strengths and Limits of the Vector Space Model]].

## Terms used on this page

- **Term-document matrix**: the $M \times N$ matrix of term weights, one row per term and one column per document.
- **Dot product**: the sum of the products of two vectors' components.
- **Euclidean length**: the square root of the sum of a vector's squared components.
- **Cosine similarity**: the dot product of two vectors divided by the product of their lengths; the cosine of the angle between them.
- **Length normalization**: dividing a vector by its length, which gives a unit vector in the same direction.
- **Euclidean distance**: the length of the difference of two vectors.
- **ntc.ntc**: in the SMART notation, natural term frequency, IDF and cosine normalization, for documents and then for the query ([[tf-idf-variants|Variants of TF-IDF Weighting]]).

## Worked problems

Problems 1 and 2 are adapted from Manning, Raghavan and Schütze (2008), Exercises 6.10 and 6.15 to 6.17, with new term frequencies and IDF values. Problem 3 is posed here on the running example.

**Problem 1 (adapted from Manning, Raghavan and Schütze, 2008, Exercises 6.10, 6.15 and 6.16).** Three documents contain four terms with these term frequencies, and the terms have these IDF values:

| Term | IDF | Doc1 | Doc2 | Doc3 |
|---|---|---|---|---|
| car | 1.2 | 12 | 2 | 5 |
| auto | 2.0 | 1 | 15 | 0 |
| insurance | 2.4 | 0 | 4 | 3 |
| best | 1.0 | 6 | 0 | 4 |

Compute the TF-IDF weights and the Euclidean-normalized document vectors, with one component for each of the four terms, and explain why the squares of each normalized vector's components add to 1.

*Solution.* Each TF-IDF weight is the term frequency times the IDF; for example, *car* in Doc1 has weight $12 \times 1.2 = 14.4$:

| Term | Doc1 | Doc2 | Doc3 |
|---|---|---|---|
| car | 14.4 | 2.4 | 6.0 |
| auto | 2.0 | 30.0 | 0 |
| insurance | 0 | 9.6 | 7.2 |
| best | 6.0 | 0 | 4.0 |

Each vector is divided by its length, the square root of the sum of its squared weights:

- Doc1: $\sqrt{14.4^2 + 2.0^2 + 6.0^2} = \sqrt{207.36 + 4 + 36} = \sqrt{247.36} \approx 15.73$.
- Doc2: $\sqrt{2.4^2 + 30.0^2 + 9.6^2} = \sqrt{5.76 + 900 + 92.16} = \sqrt{997.92} \approx 31.59$.
- Doc3: $\sqrt{6.0^2 + 7.2^2 + 4.0^2} = \sqrt{36 + 51.84 + 16} = \sqrt{103.84} \approx 10.19$.

| Term | Doc1 | Doc2 | Doc3 |
|---|---|---|---|
| car | 14.4 / 15.73 = 0.916 | 2.4 / 31.59 = 0.076 | 6.0 / 10.19 = 0.589 |
| auto | 0.127 | 0.950 | 0 |
| insurance | 0 | 0.304 | 0.707 |
| best | 0.381 | 0 | 0.393 |

(Normalized weights are computed from unrounded lengths and rounded to three decimals.) Each column's squares add to 1, up to rounding: for Doc1, $0.916^2 + 0.127^2 + 0.381^2 = 0.839 + 0.016 + 0.145 = 1.000$. The reason is that dividing every component by the length $L$ divides the sum of the squares, which is $L^2$, by $L^2$.

**Problem 2 (adapted from Manning, Raghavan and Schütze, 2008, Exercise 6.17).** With the normalized vectors of Problem 1, rank the documents for the query `car insurance` when (a) each query term has weight 1, and (b) the query weights are the terms' IDF values, 1.2 and 2.4, normalized to unit length. Compare both with the ranking by the unnormalized TF-IDF weights.

*Solution.* Both query weightings rank Doc3, Doc1, Doc2. (a) The score is the sum of the document's *car* and *insurance* components. (b) The query's length is $\sqrt{1.2^2 + 2.4^2} = \sqrt{7.2} \approx 2.683$, so its weights are $1.2/2.683 = 0.447$ and $2.4/2.683 = 0.894$:

| Document | (a) car + insurance | (b) 0.447 × car + 0.894 × insurance |
|---|---|---|
| Doc1 | 0.916 + 0 = 0.916 | 0.409 + 0 = 0.409 |
| Doc2 | 0.076 + 0.304 = 0.380 | 0.034 + 0.272 = 0.306 |
| Doc3 | 0.589 + 0.707 = 1.295 | 0.263 + 0.632 = 0.895 |

(Scores are computed from unrounded components.) The scores in (a) are not cosines, because the query $(1, 1)$ has length $\sqrt{2}$; dividing by $\sqrt{2}$ gives the cosines 0.647, 0.269 and 0.916, in the same order. The IDF weighting in (b) gives *insurance* twice the weight of *car*. That lowers the cosine of Doc1, the document without *insurance*, from 0.647 to 0.409, while Doc3's falls only from 0.916 to 0.895.

Without normalization, the sum of the *car* and *insurance* TF-IDF weights is $14.4 + 0 = 14.4$ for Doc1, $2.4 + 9.6 = 12.0$ for Doc2 and $6.0 + 7.2 = 13.2$ for Doc3, which ranks Doc1, Doc3, Doc2. Normalization moves Doc3 from second to first. Doc1 leads the unnormalized sum on its large *car* weight alone, and dividing by its length, which that same weight dominates, leaves it 0.916 on *car* and nothing on *insurance*. Doc3, the shortest vector of the three, matches both query terms, with 0.589 of its unit vector on *car* and 0.707 on *insurance*. Doc2 is the longest vector, 31.59, and most of that length is its weight on *auto*, which the query does not contain, so it stays last.

**Problem 3 (copies of the headline).** By dot product with the unnormalized TF-IDF vectors, the headline $d_1$ of the running example ranks third. Find the smallest number of copies of the headline, placed end to end in one document, that the dot product ranks first, and the cosine of that document.

*Solution.* Two copies are enough, and the cosine stays at 0.686. A document of $k$ copies has every count multiplied by $k$, so its TF-IDF vector is $k$ times that of $d_1$ and its dot product with the query is $k \times 0.106$. The largest dot product among the other documents is 0.197, for $d_3$. One copy gives 0.106, which is less. Two copies give 0.212, which is more, since $0.197 / 0.106 \approx 1.85 < 2$. Scaling a vector does not change its direction, so the cosine is 0.686 for every $k$. (The collection's IDF values are taken as fixed here. Putting the document in the collection in place of $d_1$ would not change them, since it contains the same terms.) A dot-product ranking can thus be raised by repeating a document's text, and a cosine ranking cannot.

## A cosine compares the mix of terms, not the amount

Cosine similarity scores two vectors by the proportions of their weights and ignores their size: multiplying a vector by any positive factor leaves every one of its cosines unchanged, in any number of dimensions. That is why the doubled headline and its copies score exactly what the headline does, and why the headline, whose length lies mostly on the query's terms, rises above the car review and the car-loan page, whose length lies elsewhere. Distance penalizes length and the dot product rewards it, and the three measures agree only where all lengths are equal. Discarding the amount is right when length comes from repetition, and it can overcorrect where long documents are more often relevant, which is why pivoted normalization puts part of the length back. The mix itself is only as good as the weights and the axes: raw counts let *affection* set the direction of a novel, separate axes for *car* and *auto* give the auto-insurance page nothing for its synonym, and in many dimensions the size of a cosine has to be judged against the near-zero cosines of random directions.

The pages that follow build on the measure. [[computing-vector-scores|Computing Vector Scores]] computes the same cosines while touching only the documents that share a term with the query. [[tf-idf-variants|Variants of TF-IDF Weighting]] changes the term-frequency, IDF and normalization components, including pivoted normalization. [[document-similarity|Finding Similar Documents]] compares every pair of documents and shows what that costs. [[vector-space-model-limits|Strengths and Limits of the Vector Space Model]] takes up the independence of terms and relevance feedback, and [[similarity-measures-for-embeddings|Similarity Measures for Embeddings]] carries cosine, dot product and distance to learned vectors whose lengths and signs training chose.

## References

- Bachrach, Y., Finkelstein, Y., Gilad-Bachrach, R., Katzir, L., Koenigstein, N., Nice, N., and Paquet, U. (2014). Speeding up the Xbox recommender system using a Euclidean transformation for inner-product spaces. In *Proceedings of RecSys 2014*, 257–264.
- Beyer, K., Goldstein, J., Ramakrishnan, R., and Shaft, U. (1999). When is "nearest neighbor" meaningful? In C. Beeri and P. Buneman (Eds.), *Database Theory: ICDT'99* (Lecture Notes in Computer Science, Vol. 1540, pp. 217–235). Springer. Technical report version (University of Wisconsin–Madison, Computer Sciences TR 1377, 1998); section and theorem numbers follow it.
- Dubin, D. (2004). The most influential paper Gerard Salton never wrote. *Library Trends*, 52(4), 748–764.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, Exercise 6.10 (p. 120), §6.3 (pp. 120–126, including Exercises 6.15 to 6.17), Exercise 6.18 (p. 131) and §6.4.4 (pp. 129–130). Cambridge University Press. Online edition (2009); page and exercise numbers follow it.
- Salton, G., Wong, A., and Yang, C. S. (1975). A vector space model for automatic indexing. *Communications of the ACM*, 18(11), 613–620. Cited from Dubin (2004).
- Salton, G., Yang, C. S., and Yu, C. T. (1975). A theory of term importance in automatic text analysis. *Journal of the American Society for Information Science*, 26(1), 33–44. Cited from Dubin (2004).
