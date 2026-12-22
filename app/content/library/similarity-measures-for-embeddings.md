---
title: Similarity Measures for Embeddings
summary: Dot product, cosine and Euclidean distance as ways of ranking dense vectors, on 10,000 Brown-corpus word vectors and the query money. What each measure cannot see; a proof that the three rank alike for every query exactly when all stored vectors have one length; which of them are metrics; exact reductions among maximum inner product, nearest neighbor and cosine search, with what one costs an approximate index and the asymmetric alternative; the distance ranking as the query grows; and what normalizing discards: length tied to frequency, cosines the training never fixed, hubs, a shared direction, and the choice in trained retrievers. Five worked problems.
tags: information retrieval, embeddings, cosine similarity, dot product, maximum inner product search, nearest neighbor search
parent: text-embeddings-and-dense-retrieval
---

For a fixed query, dot product, cosine and distance differ only in how they treat a stored vector's length: the dot product rewards it, the cosine ignores it and distance penalizes it. The three rank alike for every query if and only if all stored vectors have one length, and only distance is a metric. One appended coordinate turns maximum inner product search into nearest neighbor search exactly, but when the largest length is large beside the spread of the dot products, all distances crowd together and an approximate index's guarantee weakens. On 10,000 Brown-corpus word vectors, with lengths spanning a ratio of 490.8, the average overlap of two measures' top-ten lists is at most 3.39 words. Limits: measured on one set of word vectors; unit vectors show no disagreement.

Ask which words lie nearest to *money*, and the answer depends on what "near" means. Among the 10,000 Brown-corpus word vectors of [[word-embeddings|Word Embeddings]], the five largest dot products with *money* belong to *total*, *large*, *annual*, *tax* and *paid*. The five largest cosines belong to *raising*, *cash*, *total*, *sums* and *pay*, and the five smallest Euclidean distances to *raising*, *sums*, *cash*, *deduct* and *borrow*. The first list holds long vectors, the last holds short ones, and the cosine list mixes the two. The three measures are three ways of treating a vector's length, and the vectors here differ in length a great deal.

A **similarity measure**, on this page, is a function of two vectors used to order a collection of stored vectors for a query vector. The stored vectors, which in a retriever are passage vectors, are written $\vec{p}_1, \dots, \vec{p}_N$, and the query vector $\vec{q}$; all lie in $\mathbb{R}^m$. The choice matters twice in a dense retriever: an encoder is trained to make one measure high for relevant pairs, and an index is built to search by one measure. When the two are not the same measure, the index ranks by a quantity the training never looked at.

This page assumes [[cosine-similarity|Cosine Similarity]], which defines the three measures for term vectors and proves four facts used here without proof again: the Cauchy–Schwarz inequality, the identity $\lvert \vec{v}_1 - \vec{v}_2 \rvert^2 = 2(1 - \cos\theta)$ for unit vectors, the agreement of the three rankings when all document vectors have one length, and one extra coordinate that turns a dot-product ranking into a distance ranking. It also assumes the word vectors of [[word-embeddings|Word Embeddings]]. It is the home of the measures' invariances, of the converse of the equal-length result, of which measures are metrics, of the reductions among the three search problems, and of what normalizing a learned vector discards. It follows Bachrach et al. (2014, §3) for the reductions, Shrivastava and Li (2014, §3) and Neyshabur and Srebro (2015, §3 and §4) for hashing, Radovanović, Nanopoulos and Ivanović (2010) for hubs and Steck, Ekanadham and Kallus (2024, §2) for rescaled factors. Every number on the word vectors and in the worked problems is computed by `tools/experiments/dense/similarity-measures-for-embeddings.py` in the site's repository, which fails if the page shows a number it did not compute; the vectors come from `brown_sgns.py` in the same folder.

## Three measures on the same vectors

The running example is a set of $N = 10{,}000$ vectors in $m = 100$ dimensions: the word vectors that [[word-embeddings|Word Embeddings]] computes from the Brown corpus, about a million words, by factorizing the matrix of shifted positive pointwise mutual information with shift $\ln 5$ and splitting the singular values symmetrically between word and context vectors. No seed enters them. Each word's vector plays the part of a passage vector, and the vector of a query word plays the query. Word vectors serve here because the whole collection fits in a few tables and every reader can judge the neighbors. Nothing below depends on the vectors standing for words.

The three measures are these.

- The **dot product** $\vec{q} \cdot \vec{p} = \sum_{i=1}^{m} q_i p_i$. Larger means more similar.
- The **cosine** $\cos(\vec{q}, \vec{p}) = \vec{q} \cdot \vec{p} \,/\, (\lvert \vec{q} \rvert \lvert \vec{p} \rvert)$, where $\lvert \vec{p} \rvert = \sqrt{\vec{p} \cdot \vec{p}}$ is the length. Larger means more similar. It is defined for nonzero vectors.
- The **Euclidean distance** $\lvert \vec{q} - \vec{p} \rvert$. Smaller means more similar.

The table gives the five best stored vectors under each measure for the query *money*, whose vector has length 1.04, with each measure's value to two decimals. The word itself is left out of every list.

| Rank | Dot product | Cosine | Distance |
|---|---|---|---|
| 1 | *total* 0.68 | *raising* 0.52 | *raising* 0.91 |
| 2 | *large* 0.66 | *cash* 0.50 | *sums* 0.93 |
| 3 | *annual* 0.59 | *total* 0.46 | *cash* 0.94 |
| 4 | *tax* 0.54 | *sums* 0.46 | *deduct* 0.95 |
| 5 | *paid* 0.54 | *pay* 0.46 | *borrow* 0.95 |

The lengths of the retrieved vectors account for the three columns. The dot-product column holds long vectors: *total* 1.40, *large* 1.70, *annual* 1.44, *tax* 1.68, *paid* 1.21. The distance column holds short ones: *raising* 0.76, *sums* 0.46, *cash* 0.77, *deduct* 0.48, *borrow* 0.33. The cosine column mixes the two, with *total* at 1.40 next to *sums* at 0.46 and *pay* at 0.99.

Two identities say why length decides the columns. The first is $\vec{q} \cdot \vec{p} = \lvert \vec{q} \rvert \lvert \vec{p} \rvert \cos(\vec{q}, \vec{p})$: for a fixed query, ranking by dot product is ranking by the cosine multiplied by the stored vector's length, so length is rewarded. The second is the expansion of the squared distance,

$$\lvert \vec{q} - \vec{p} \rvert^2 = \lvert \vec{q} \rvert^2 + \lvert \vec{p} \rvert^2 - 2\, \vec{q} \cdot \vec{p}.$$

The term $\lvert \vec{q} \rvert^2$ is the same for every stored vector. Ranking by increasing distance is therefore ranking by decreasing $\vec{q} \cdot \vec{p} - \tfrac{1}{2} \lvert \vec{p} \rvert^2$, so length is penalized. The cosine does neither. In words: the dot product is the cosine weighted up by length, and distance is the dot product charged for length.

The Brown vectors differ a great deal in length. The shortest has length 0.005 and the longest 2.336, a ratio of 490.8, with a median of 0.552. The identities therefore predict frequent disagreement, and it is there. Over all 10,000 words taken as queries, the lists of ten nearest neighbors share on average 2.80 words between dot product and cosine, 3.39 between cosine and distance, and 0.28 between dot product and distance. No query has the same ten neighbors in the same order under any two of the measures. Only 73 of the 10,000 queries have even the same first neighbor under all three.

**Example (a common misreading).** "Cosine, dot product and distance are interchangeable for embeddings." They are interchangeable for unit vectors, such as the outputs of the encoder that [[sentence-and-passage-encoders|Sentence and Passage Encoders]] runs. For the Brown vectors, of unequal length, they share fewer than four of ten neighbors. The statement is true under a condition, and the theorem in the section on agreement below states the condition exactly: one length for all stored vectors.

## What each measure is blind to

Each measure is unchanged by certain transformations of the vectors, and those transformations are the information the measure cannot see. Four kinds matter. A **rotation** (more precisely an orthogonal map, which also covers reflections) is a matrix $R$ with $R^{\mathsf{T}} R = I$. A **scaling** multiplies a vector by a positive number. A **translation** adds one fixed vector $\vec{t}$ to every vector it is applied to. The table states what the ranking of the stored vectors does under each, and the proofs follow it.

| Transformation | Dot product | Cosine | Distance |
|---|---|---|---|
| Rotate query and stored vectors together | unchanged | unchanged | unchanged |
| Scale the query | unchanged | unchanged | changes |
| Scale each stored vector by its own factor | changes | unchanged | changes |
| Translate the stored vectors only | unchanged | changes | changes |
| Translate query and stored vectors together | changes | changes | unchanged |

**Rotation.** $(R\vec{q}) \cdot (R\vec{p}) = \vec{q}^{\mathsf{T}} R^{\mathsf{T}} R\, \vec{p} = \vec{q} \cdot \vec{p}$. Lengths are dot products of a vector with itself, and a squared distance is the dot product of a difference with itself, where $R\vec{q} - R\vec{p} = R(\vec{q} - \vec{p})$. So all three measures keep their values, and all three rankings are unchanged. The coordinate axes of an embedding space carry no meaning that any of these measures can use.

**Scaling the query.** Replace $\vec{q}$ by $\lambda \vec{q}$ with $\lambda > 0$. Every dot product is multiplied by $\lambda$ and every cosine is unchanged, so both rankings stay. The distance ranking is by $\lambda\, \vec{q} \cdot \vec{p} - \tfrac{1}{2} \lvert \vec{p} \rvert^2$, in which $\lambda$ sets the exchange rate between the dot product and the length penalty, so it can change. The section on the distance ranking as the query grows follows it as $\lambda$ grows.

**Scaling the stored vectors.** Multiply $\vec{p}_i$ by $\lambda_i > 0$. The cosine is unchanged, because numerator and denominator are both multiplied by $\lambda_i$. The dot product is multiplied by $\lambda_i$, so any stored vector with a positive dot product can be moved to the top by making it long enough, and the ranking changes. The distance changes too.

**Translating the stored vectors only.** $\vec{q} \cdot (\vec{p} + \vec{t}) = \vec{q} \cdot \vec{p} + \vec{q} \cdot \vec{t}$, and the added term is the same for every stored vector, so the dot-product ranking is unchanged. Cosine and distance both change in general, because the lengths $\lvert \vec{p} + \vec{t} \rvert$ change by different amounts.

**Translating everything.** $(\vec{q} + \vec{t}) - (\vec{p} + \vec{t}) = \vec{q} - \vec{p}$, so distances are unchanged. The dot product becomes $\vec{q} \cdot \vec{p} + \vec{q} \cdot \vec{t} + \vec{t} \cdot \vec{p} + \lvert \vec{t} \rvert^2$, and the term $\vec{t} \cdot \vec{p}$ differs between stored vectors, so the ranking changes. The cosine changes as well.

**Example (every "changes" in the table).** Take $\vec{q} = (1, 0)$, $\vec{p}_1 = (0, 1)$ and $\vec{p}_2 = (1, 2)$. The dot products are 0 and 1, the cosines 0 and 0.447, and the squared distances 2 and 4. So the dot product and the cosine put $\vec{p}_2$ first, and the distance puts $\vec{p}_1$ first. Translate the two stored vectors by $\vec{t} = (-2, -2)$, to $(-2, -1)$ and $(-1, 0)$. The dot products become $-2$ and $-1$, with $\vec{p}_2$ still first. The cosines become $-0.894$ and $-1$, so the cosine now puts $\vec{p}_1$ first, and the squared distances become 10 and 4, so the distance now puts $\vec{p}_2$ first. Translate the query as well, to $(-1, -2)$. The squared distances are 2 and 4 again. The dot products are 4 and 1 and the cosines 0.800 and 0.447, so both now put $\vec{p}_1$ first. For scaling a stored vector, return to the original three vectors and halve $\vec{p}_2$ to $(\tfrac{1}{2}, 1)$: its squared distance from the query falls from 4 to 1.25, below the 2 of $\vec{p}_1$. For the dot product, in Problem 1 below the vector $(2, 2)$ has dot product 6 with the query against 10 for $(4, 2)$, and doubling it gives 12. Problem 4 shows the distance ranking changing as the query is scaled.

The rows say what each measure treats as noise. The cosine treats length as noise. The distance treats position relative to the origin as noise. The dot product treats neither as noise, so its ranking depends both on where the origin is and on how long each stored vector is. An index can use these invariances. Bachrach et al. (2014, §4.1) first transform a dot-product search into a distance search, then subtract the mean of the transformed vectors and rotate them onto their principal components before building a tree, a step they justify by the invariance of nearest neighbor search to shifts and rotations; the last row of the table and the first are that justification.

## The three rankings agree exactly when the lengths are equal

For term vectors, [[cosine-similarity|Cosine Similarity]] proves that equal lengths make the three rankings one. The converse needs a construction: for any two stored vectors of unequal length, a query can be written down that two of the measures order in opposite ways. Together they make equal length the exact condition.

Two measures **rank alike for every query** if, for every nonzero query $\vec{q}$ and every two stored vectors, one measure puts the first strictly above the second exactly when the other does. Ties therefore have to coincide as well.

**Theorem 1.** Let $\vec{p}_1, \dots, \vec{p}_N$ be nonzero vectors in $\mathbb{R}^m$.

1. If all of them have the same length, then dot product, cosine and Euclidean distance rank alike for every query.
2. If two of them, $\vec{p}_i$ and $\vec{p}_j$, have different lengths, then dot product and distance do not rank alike for every query, and neither do cosine and distance. Cosine and dot product do not rank alike for every query either, unless $\vec{p}_i$ and $\vec{p}_j$ point in exactly opposite directions.

So the three measures rank alike for every query if and only if all stored vectors have one length.

**Proof of part 1.** This is the proposition of [[cosine-similarity|Cosine Similarity]], repeated in two lines. If every length is $L$, the dot product is $L \lvert \vec{q} \rvert$ times the cosine, a positive constant times it. The distance ranks by $\vec{q} \cdot \vec{p} - \tfrac{1}{2} L^2$, the dot product less a constant. Multiplying by a positive constant and subtracting a constant preserve strict order and ties.

**Proof of part 2.** Name the two vectors so that $\lvert \vec{p}_i \rvert < \lvert \vec{p}_j \rvert$, and write $\vec{u}_i = \vec{p}_i / \lvert \vec{p}_i \rvert$ and $\vec{u}_j = \vec{p}_j / \lvert \vec{p}_j \rvert$ for their directions. Each of the three claims is proved by exhibiting a query.

*Dot product against distance.* Take $\vec{q} = \varepsilon (\vec{p}_j - \vec{p}_i)$ with

$$\varepsilon = \frac{\lvert \vec{p}_j \rvert^2 - \lvert \vec{p}_i \rvert^2}{4\, \lvert \vec{p}_j - \vec{p}_i \rvert^2} > 0.$$

The vectors differ, since their lengths do, so the denominator is not zero and $\vec{q} \neq \vec{0}$. The dot product prefers $\vec{p}_j$: $\vec{q} \cdot \vec{p}_j - \vec{q} \cdot \vec{p}_i = \varepsilon \lvert \vec{p}_j - \vec{p}_i \rvert^2 > 0$. The distance ranks by the key $\vec{q} \cdot \vec{p} - \tfrac{1}{2} \lvert \vec{p} \rvert^2$, and the key of $\vec{p}_i$ minus the key of $\vec{p}_j$ is

$$-\varepsilon \lvert \vec{p}_j - \vec{p}_i \rvert^2 + \tfrac{1}{2}\left(\lvert \vec{p}_j \rvert^2 - \lvert \vec{p}_i \rvert^2\right) = \left(-\tfrac{1}{4} + \tfrac{1}{2}\right)\left(\lvert \vec{p}_j \rvert^2 - \lvert \vec{p}_i \rvert^2\right) > 0.$$

So the distance prefers $\vec{p}_i$, and the two measures order the pair in opposite ways.

*Cosine against distance.* Suppose first that the directions differ, $\vec{u}_i \neq \vec{u}_j$. Then $\vec{u}_i \cdot \vec{u}_j < 1$, because $\lvert \vec{u}_i - \vec{u}_j \rvert^2 = 2 - 2\, \vec{u}_i \cdot \vec{u}_j$ is positive. Take $\vec{q} = \lambda \vec{u}_j$ with $\lambda > 0$ to be chosen. The cosine prefers $\vec{p}_j$ for every such $\lambda$: $\cos(\vec{q}, \vec{p}_j) = 1 > \vec{u}_i \cdot \vec{u}_j = \cos(\vec{q}, \vec{p}_i)$. The distance prefers $\vec{p}_i$ when $\lambda\, \vec{u}_j \cdot \vec{p}_i - \tfrac{1}{2} \lvert \vec{p}_i \rvert^2 > \lambda \lvert \vec{p}_j \rvert - \tfrac{1}{2} \lvert \vec{p}_j \rvert^2$, that is, when

$$\lambda \left(\lvert \vec{p}_j \rvert - \vec{u}_j \cdot \vec{p}_i\right) < \tfrac{1}{2}\left(\lvert \vec{p}_j \rvert^2 - \lvert \vec{p}_i \rvert^2\right).$$

The bracket on the left is positive, since $\vec{u}_j \cdot \vec{p}_i \le \lvert \vec{p}_i \rvert < \lvert \vec{p}_j \rvert$ by the Cauchy–Schwarz inequality. The right side is positive. So $\lambda = (\lvert \vec{p}_j \rvert^2 - \lvert \vec{p}_i \rvert^2) / (4 (\lvert \vec{p}_j \rvert - \vec{u}_j \cdot \vec{p}_i))$ satisfies it, and for that query the two measures order the pair in opposite ways. Now suppose the directions are equal, $\vec{u}_i = \vec{u}_j$. Then the cosine ties the two vectors for every query. For the query $\vec{q} = \vec{p}_i$ the distance to $\vec{p}_i$ is zero and the distance to $\vec{p}_j$ is not, so the distance does not tie them.

*Cosine against dot product.* Write $c = \vec{u}_i \cdot \vec{u}_j$ and $r = \lvert \vec{p}_i \rvert / \lvert \vec{p}_j \rvert$, so that $-1 \le c \le 1$ and $0 < r < 1$. There are three cases.

If $-1 < c < 1$, take $\vec{q} = \vec{u}_i + (1 - \delta)\, \vec{u}_j$ with

$$\delta = \frac{(1 + c)(1 - r)}{2 (1 - rc)}.$$

Then $\delta > 0$, and $\delta < 1$ because $(1 + c)(1 - r) < 2(1 - rc)$ rearranges to $c(1 + r) < 1 + r$, which holds as $c < 1$. The query is not zero, since $\vec{u}_i$ has length 1 and $(1 - \delta)\vec{u}_j$ has length less than 1. Its dot products with the two directions are $\vec{q} \cdot \vec{u}_i = 1 + (1 - \delta) c$ and $\vec{q} \cdot \vec{u}_j = c + (1 - \delta)$. The cosine prefers $\vec{p}_i$:

$$\cos(\vec{q}, \vec{p}_i) - \cos(\vec{q}, \vec{p}_j) = \frac{\vec{q} \cdot \vec{u}_i - \vec{q} \cdot \vec{u}_j}{\lvert \vec{q} \rvert} = \frac{\delta (1 - c)}{\lvert \vec{q} \rvert} > 0.$$

The dot product prefers $\vec{p}_j$:

$$\vec{q} \cdot \vec{p}_j - \vec{q} \cdot \vec{p}_i = \lvert \vec{p}_j \rvert \left[(1 + c)(1 - r) - \delta (1 - rc)\right] = \tfrac{1}{2} \lvert \vec{p}_j \rvert (1 + c)(1 - r) > 0.$$

If $c = 1$, the two vectors point the same way. The cosine ties them for every query. For $\vec{q} = \vec{p}_i$ the dot products are $\lvert \vec{p}_i \rvert^2$ and $\lvert \vec{p}_i \rvert \lvert \vec{p}_j \rvert$, which differ. The measures do not rank alike.

If $c = -1$, then $\vec{p}_j = -(\lvert \vec{p}_j \rvert / \lvert \vec{p}_i \rvert)\, \vec{p}_i$. For any query, $\cos(\vec{q}, \vec{p}_j) = -\cos(\vec{q}, \vec{p}_i)$ and $\vec{q} \cdot \vec{p}_j$ is a negative multiple of $\vec{q} \cdot \vec{p}_i$. Both measures put $\vec{p}_i$ first when $\vec{q} \cdot \vec{p}_i > 0$, put $\vec{p}_j$ first when it is negative, and tie when it is zero. This is the exception in the statement, and it is a real one. $\blacksquare$

The last sentence of the theorem follows: if all lengths are equal, part 1 applies, and if two lengths differ, the first claim of part 2 already separates dot product from distance. The exception in part 2 concerns one pair of measures only. A collection of two vectors $\vec{p}$ and $-2\vec{p}$ has unequal lengths, and cosine and dot product still rank it alike for every query, but the distance does not.

**Check on the running example.** Divide each of the 10,000 Brown vectors by its length. The lists of ten nearest neighbors by cosine and by distance between the normalized vectors are then identical, in the same order, for all 10,000 queries. For 200 queries drawn at random (one draw, seed 2026) the distances were also computed directly, by subtracting the vectors and taking the length, with no use of the expansion: the order of the ten nearest is the cosine order for every one of them, and the nearest distance equals $\sqrt{2(1 - \cos\theta)}$ to nine decimal places. The dot product of unit vectors is the cosine, so all three lists coincide. Before normalization no query had two identical lists.

The theorem is about every possible query. For a particular set of queries the measures can agree by chance, and the closer the stored lengths are to one another, the smaller the length terms that can reorder a pair; the page has not measured how often near-equal lengths still disagree. Problem 3 builds the separating query for a pair of vectors by the proof's own formula.

## Which of the measures are distances

Indexes that avoid comparing the query with every stored vector rely on geometry, and much of that geometry needs a distance. Bachrach et al. (2014, §3.1) state the problem for the dot product: the triangle inequality does not hold when an inner product compares vectors, and, in their words, "Many efficient search data structures rely on the triangle inequality". [[vector-search|Vector Search]] introduces such indexes. Sparse term vectors avoid the problem differently: [[computing-vector-scores|Computing Vector Scores]] ranks them by cosine through an inverted index, which touches only the documents that share a term with the query. A dense vector has almost no zero coordinates, so an inverted index over its coordinates would list nearly every stored vector under every coordinate and skip almost nothing. Which of the three measures is a distance therefore decides which indexes can serve it directly.

A **metric** on a set is a function $d$ of two points such that $d(x, y) \ge 0$ with equality exactly when $x = y$, $d(x, y) = d(y, x)$, and the **triangle inequality** $d(x, z) \le d(x, y) + d(y, z)$ holds. The triangle inequality is what lets an index discard points unseen: if $y$ is far from the query and $z$ is close to $y$, then $z$ is far from the query.

**Euclidean distance is a metric.** The first two properties are immediate. For the third, put $\vec{a} = \vec{x} - \vec{y}$ and $\vec{b} = \vec{y} - \vec{z}$. Then $\lvert \vec{a} + \vec{b} \rvert^2 = \lvert \vec{a} \rvert^2 + 2\, \vec{a} \cdot \vec{b} + \lvert \vec{b} \rvert^2 \le \lvert \vec{a} \rvert^2 + 2 \lvert \vec{a} \rvert \lvert \vec{b} \rvert + \lvert \vec{b} \rvert^2 = (\lvert \vec{a} \rvert + \lvert \vec{b} \rvert)^2$ by the Cauchy–Schwarz inequality, which [[cosine-similarity|Cosine Similarity]] proves. Taking square roots gives $\lvert \vec{x} - \vec{z} \rvert \le \lvert \vec{x} - \vec{y} \rvert + \lvert \vec{y} - \vec{z} \rvert$.

**One minus the cosine is not a metric.** The quantity $1 - \cos(\vec{x}, \vec{y})$ is often called the cosine distance. Take three unit vectors in the plane at 0, 45 and 90 degrees. From the first to the second, $1 - \cos 45^\circ = 0.293$, and the same from the second to the third. The two legs add to 0.586. From the first to the third it is $1 - \cos 90^\circ = 1$, which is more than the two legs together. The triangle inequality fails. It also gives 0 for two different vectors that point the same way.

**The angle between unit vectors is a metric.** Let $\theta(\vec{x}, \vec{y}) = \arccos(\vec{x} \cdot \vec{y})$ for unit vectors, a number between 0 and $\pi$. It is zero exactly when $\vec{x} \cdot \vec{y} = 1$, which for unit vectors means $\lvert \vec{x} - \vec{y} \rvert^2 = 2 - 2 = 0$, that is, $\vec{x} = \vec{y}$. It is symmetric. For the triangle inequality take unit vectors $\vec{x}, \vec{y}, \vec{z}$ and write $\alpha = \theta(\vec{x}, \vec{y})$ and $\beta = \theta(\vec{y}, \vec{z})$. If $\alpha + \beta \ge \pi$ there is nothing to prove, since no angle exceeds $\pi$. Otherwise split $\vec{x}$ and $\vec{z}$ into their parts along $\vec{y}$ and across it:

$$\vec{x} = \cos\alpha\; \vec{y} + \sin\alpha\; \vec{x}', \qquad \vec{z} = \cos\beta\; \vec{y} + \sin\beta\; \vec{z}',$$

where $\vec{x}'$ and $\vec{z}'$ are unit vectors at right angles to $\vec{y}$. (The part of $\vec{x}$ along $\vec{y}$ is $(\vec{x} \cdot \vec{y})\, \vec{y} = \cos\alpha\, \vec{y}$. What remains is at right angles to $\vec{y}$ and has squared length $1 - \cos^2\alpha = \sin^2\alpha$. If $\sin\alpha = 0$, any unit vector at right angles to $\vec{y}$ serves as $\vec{x}'$.) Multiplying out, and using $\vec{y} \cdot \vec{x}' = \vec{y} \cdot \vec{z}' = 0$,

$$\vec{x} \cdot \vec{z} = \cos\alpha \cos\beta + \sin\alpha \sin\beta\; (\vec{x}' \cdot \vec{z}') \;\ge\; \cos\alpha \cos\beta - \sin\alpha \sin\beta = \cos(\alpha + \beta).$$

The inequality holds because the sines are not negative and $\vec{x}' \cdot \vec{z}' \ge -1$. The arccosine is a decreasing function, and $\alpha + \beta$ lies between 0 and $\pi$, so $\theta(\vec{x}, \vec{z}) \le \alpha + \beta$.

So on unit vectors there are two metrics that order vectors exactly as the cosine does: the angle, and the Euclidean distance $\sqrt{2(1 - \cos\theta)}$, the chord under that angle. Cosine search over normalized vectors is therefore a metric search, and any index for Euclidean distance can run it. Knowledge graph embedding uses a distance directly: TransE scores a triple by the negative distance between the head plus the relation and the tail, in the $L_1$ or the $L_2$ norm ([[knowledge-graph-embeddings|Knowledge Graph Embeddings]]).

**The dot product is not a distance in any form.** No function that decreases with the dot product can be a metric, because a metric makes every point its own nearest neighbor, and under the dot product a vector need not be its own best match. The dot product of $\vec{p}$ with itself is $\lvert \vec{p} \rvert^2$, and a longer vector in a similar direction beats it. Among the 10,000 Brown vectors, 6,543 (65.4%) have a larger dot product with some other word's vector than with their own. Shrivastava and Li (2014, §3.1, Theorem 1) use exactly this observation to prove that no locality-sensitive hash family, in the usual sense where one hash function is applied to query and data alike, exists for maximum inner product search over the whole space $\mathbb{R}^m$: a point collides with itself with probability 1, and the definition would require some other point to collide with it more often. [[locality-sensitive-hashing|Locality-Sensitive Hashing]] defines such families. The proof needs stored vectors of unbounded length, and the section on the asymmetric map below shows what changes once lengths are bounded. Either way, a search by dot product has to be turned into something else before a metric index can serve it.

## Turning one search into another

The dot product is no metric, yet an index built for a metric can still answer a dot-product search, because appending one coordinate to every vector rewrites the search exactly. Three search problems are involved. Given the stored vectors and a query, each asks for an index $i$:

- **maximum inner product search** (MIPS): the $i$ that maximizes $\vec{q} \cdot \vec{p}_i$;
- **nearest neighbor search** (NNS): the $i$ that minimizes $\lvert \vec{q} - \vec{p}_i \rvert$;
- **maximum cosine search** (MCS): the $i$ that maximizes $\cos(\vec{q}, \vec{p}_i)$.

"Inner product" is another name for the dot product, kept here because the problem is always called by it. A **reduction** from one problem to another is a pair of maps, one applied to every stored vector when the index is built and one applied to the query, such that the ranking of the transformed vectors under the second measure is the ranking of the original vectors under the first. Bachrach et al. (2014, §3, Definition 2) define a reduction by the index it returns; the definition here asks for the whole ranking, and each reduction below preserves it. They state the four below as their Theorems 1 to 4, for use in the Xbox recommender system, where a user vector is the query and item vectors are stored. The proofs are written out here in this page's notation.

**Proposition 1 (MIPS to NNS, one more dimension).** Let $M$ be any number with $M \ge \lvert \vec{p}_i \rvert$ for all $i$. Map $\vec{p}$ to $\hat{p} = (\vec{p},\ \sqrt{M^2 - \lvert \vec{p} \rvert^2})$ and $\vec{q}$ to $\hat{q} = (\vec{q},\ 0)$. Then $\lvert \hat{q} - \hat{p} \rvert^2 = \lvert \vec{q} \rvert^2 + M^2 - 2\, \vec{q} \cdot \vec{p}$, so the order by increasing distance is the order by decreasing dot product.

This is the proposition proved in [[cosine-similarity|Cosine Similarity]], where $M$ is the largest length, and Theorem 1 of Bachrach et al. (2014, §3.1), who also take the largest length. The proof uses only that the square root is real: the new coordinate makes every $\hat{p}$ have length exactly $M$ and leaves every dot product with $\hat{q}$ unchanged, and the expansion of the squared distance does the rest. So any upper bound on the lengths serves as $M$.

**Proposition 2 (NNS to MIPS, one more dimension).** Map $\vec{p}$ to $\tilde{p} = (\vec{p},\ -\tfrac{1}{2} \lvert \vec{p} \rvert^2)$ and $\vec{q}$ to $\tilde{q} = (\vec{q},\ 1)$. Then $\tilde{q} \cdot \tilde{p} = \tfrac{1}{2}\left(\lvert \vec{q} \rvert^2 - \lvert \vec{q} - \vec{p} \rvert^2\right)$, so the order by decreasing dot product is the order by increasing distance.

**Proof.** $\tilde{q} \cdot \tilde{p} = \vec{q} \cdot \vec{p} - \tfrac{1}{2} \lvert \vec{p} \rvert^2$. The expansion of the squared distance gives $\vec{q} \cdot \vec{p} - \tfrac{1}{2} \lvert \vec{p} \rvert^2 = \tfrac{1}{2} \lvert \vec{q} \rvert^2 - \tfrac{1}{2} \lvert \vec{q} - \vec{p} \rvert^2$. The first term does not depend on the stored vector, and the second decreases as the distance grows. $\blacksquare$

Bachrach et al. (2014, §3.1, Theorem 2) state this reduction with other maps. As printed, their proof pairs the stored vector $(\lvert \vec{p} \rvert^2, \vec{p})$ with the query $(1, -2\vec{q})$ and takes the largest dot product, $\lvert \vec{p} \rvert^2 - 2\, \vec{q} \cdot \vec{p}$; that is the squared distance less $\lvert \vec{q} \rvert^2$, so its largest value marks the farthest stored vector, not the nearest. With the query $(-1, 2\vec{q})$ the dot product is $2(\vec{q} \cdot \vec{p} - \tfrac{1}{2} \lvert \vec{p} \rvert^2)$, twice the one in Proposition 2, and the largest marks the nearest. The sign reading is the site's, from the printed page.

**Proposition 3 (MIPS to MCS, one more dimension).** With $\hat{p}$ and $\hat{q}$ as in Proposition 1 and $\vec{q} \neq \vec{0}$, $\cos(\hat{q}, \hat{p}) = \vec{q} \cdot \vec{p} \,/\, (\lvert \vec{q} \rvert M)$, so the order by cosine is the order by dot product.

**Proof.** $\hat{q} \cdot \hat{p} = \vec{q} \cdot \vec{p}$, $\lvert \hat{q} \rvert = \lvert \vec{q} \rvert$ and $\lvert \hat{p} \rvert = M$. The denominator $\lvert \vec{q} \rvert M$ is the same positive number for every stored vector. $\blacksquare$

**Proposition 4 (MCS to MIPS, no new dimension).** Map each nonzero $\vec{p}$ to $\vec{p} / \lvert \vec{p} \rvert$ and leave the query alone. Then $\vec{q} \cdot (\vec{p} / \lvert \vec{p} \rvert) = \lvert \vec{q} \rvert \cos(\vec{q}, \vec{p})$, so the order by dot product is the order by cosine.

**Proof.** The identity is the definition of the cosine multiplied by $\lvert \vec{q} \rvert$, which is positive and the same for every stored vector. $\blacksquare$

The four close a circle. Nearest neighbor search becomes maximum inner product search by Proposition 2 and then maximum cosine search by Proposition 3, at a cost of two coordinates. Maximum cosine search becomes maximum inner product search by Proposition 4 and then nearest neighbor search by Proposition 1, where the appended coordinate is zero because unit vectors already have $M = 1$: this is the statement that cosine search is nearest neighbor search among unit vectors. So an exact index for any one of the three problems is an exact index for the other two. Bachrach et al. (2014, §3.1, Theorem 5) also state a direct reduction from nearest neighbor search to cosine search with one added coordinate; its printed proof applies the maps of their Theorem 1 and ends at the nearest neighbor among the transformed vectors, not the original ones, so this page uses the two-coordinate route instead. Karpukhin et al. (2020, §3.1) make the general point for retrieval in their own words: most decomposable similarity functions "are some transformations of Euclidean distance".

**Check on the running example.** For each of 200 queries drawn at random (one draw, seed 2026), all 10,000 Brown vectors were transformed as each proposition says, and the ten best were found by the target measure, with distances computed directly. In every case the list is the list of the source measure, in the same order.

### What the exact reduction costs an approximate index

The reduction of Proposition 1 is exact, and an exact search after it returns the exact answer. Indexes at scale are approximate, and for them the reduction has a price that the algebra hides: it pushes all distances together.

After the reduction every stored vector sits on a sphere of radius $M$, and the squared distance from the query is $\lvert \vec{q} \rvert^2 + M^2 - 2\, \vec{q} \cdot \vec{p}$. When $M^2$ is large beside the spread of the dot products, all distances are nearly equal. For the Brown vectors $M = 2.336$. Leave the query word's own vector out of both counts. Before the reduction, the farthest of the other 9,999 vectors is 5.01 times as far from the query as the nearest, taking the median over all 10,000 queries. After it, the farthest is only 1.109 times as far as the nearest.

That matters because the guarantee of an approximate index is often multiplicative: it promises a point whose distance is at most $(1 + \varepsilon)$ times the smallest distance. Translate that promise back into dot products. Let $\vec{p}^*$ be the true maximizer and $d_*^2 = \lvert \vec{q} \rvert^2 + M^2 - 2\, \vec{q} \cdot \vec{p}^*$ its squared distance after the reduction. A returned vector $\vec{p}$ with $\lvert \hat{q} - \hat{p} \rvert \le (1 + \varepsilon)\, d_*$ satisfies $\lvert \vec{q} \rvert^2 + M^2 - 2\, \vec{q} \cdot \vec{p} \le (1 + \varepsilon)^2 d_*^2$, and subtracting the definition of $d_*^2$ gives

$$\vec{q} \cdot \vec{p} \;\ge\; \vec{q} \cdot \vec{p}^* - \left(\varepsilon + \tfrac{1}{2}\varepsilon^2\right) d_*^2.$$

The loss in dot product is bounded by a multiple of $d_*^2$, which contains $M^2$. For the Brown vectors a guarantee with $1 + \varepsilon = 1.109$ is met, for at least half of the queries, by every other vector in the collection, since none is farther than that multiple of the nearest distance. A guarantee that was informative for the original distances says nothing after the reduction unless $\varepsilon$ is made much smaller. [[vector-search-on-disk-and-with-filters|Vector Search on Disk and with Filters]] describes a compression of vectors designed for dot-product search itself, rather than for the distances of a reduction.

The second cost is in maintenance. The appended coordinate depends on $M$. If a new vector arrives that is longer than $M$, every stored vector's last coordinate must be recomputed and the index rebuilt. Choosing $M$ with room to spare avoids that, and by the bound above it makes the first cost worse.

### The asymmetric map, and the symmetric hash that followed

Maximum inner product search was turned into a nearest neighbor search twice in 2014, once approximately and once exactly. Shrivastava and Li (2014, §3.3) gave the approximate version after proving that no symmetric hash exists over all of $\mathbb{R}^m$, and they describe it as, to their knowledge, "the first connection between solving un-normalized MIPS and approximate near neighbor search". Bachrach et al. (2014) published the exact one-coordinate reduction of Proposition 1 the same year. Comparing the two shows how much the single square-root coordinate achieves.

Shrivastava and Li scale the stored vectors by one common factor so that every length is at most some $U < 1$, and scale the query to length 1; neither changes the dot-product ranking. For a whole number $t \ge 1$ (their $m$), they append $t$ coordinates:

$$P(\vec{p}) = \left(\vec{p},\ \lvert \vec{p} \rvert^2,\ \lvert \vec{p} \rvert^4,\ \dots,\ \lvert \vec{p} \rvert^{2^t}\right), \qquad Q(\vec{q}) = \left(\vec{q},\ \tfrac{1}{2},\ \dots,\ \tfrac{1}{2}\right).$$

The stored vectors and the query get different maps, which is why the scheme is called asymmetric.

**Proposition 5 (Shrivastava and Li, 2014, §3.3, eq. 17).** For $\lvert \vec{q} \rvert = 1$, $\lvert Q(\vec{q}) - P(\vec{p}) \rvert^2 = 1 + \tfrac{t}{4} - 2\, \vec{q} \cdot \vec{p} + \lvert \vec{p} \rvert^{2^{t+1}}$.

**Proof.** The squared length of $P(\vec{p})$ is $\lvert \vec{p} \rvert^2 + \lvert \vec{p} \rvert^4 + \dots + \lvert \vec{p} \rvert^{2^{t+1}}$, since the square of $\lvert \vec{p} \rvert^{2^i}$ is $\lvert \vec{p} \rvert^{2^{i+1}}$. The squared length of $Q(\vec{q})$ is $1 + t/4$. Their dot product is $\vec{q} \cdot \vec{p} + \tfrac{1}{2}(\lvert \vec{p} \rvert^2 + \lvert \vec{p} \rvert^4 + \dots + \lvert \vec{p} \rvert^{2^t})$. In the squared distance, which is the two squared lengths less twice the dot product, the powers $\lvert \vec{p} \rvert^2$ to $\lvert \vec{p} \rvert^{2^t}$ cancel and the last power $\lvert \vec{p} \rvert^{2^{t+1}}$ remains. $\blacksquare$

The last term is the error. It is at most $U^{2^{t+1}}$, which falls very fast as $t$ grows: with $U = 0.83$, the value the authors recommend together with three appended coordinates (§3.5), it is at most 0.475 for one appended coordinate, 0.225 for two and 0.051 for three. So nearest neighbor search on the transformed vectors answers maximum inner product search approximately. Over all 10,000 queries on the Brown vectors, the nearest transformed vector is the true maximizer for 7,120 queries with one appended coordinate, 9,203 with two, and 9,924 with three. The exact reduction of Proposition 1 gets every one with a single coordinate.

Neyshabur and Srebro (2015) then separated two questions that the impossibility proof had joined. Over all of $\mathbb{R}^m$, they prove, no asymmetric hash works either (§3, Theorem 3.1). The asymmetric hash of Shrivastava and Li is stated for normalized queries and bounded stored vectors, and on that pair of spaces a symmetric hash exists: the map of Proposition 1 with $M = 1$, which they credit to Bachrach et al. (2014), followed by the sign of a random projection (§4.2). A unit query gets the appended coordinate $\sqrt{1 - 1} = 0$, so query and stored vectors pass through the same map. They report stronger theoretical guarantees than the asymmetric hash and better precision and recall on the Netflix and Movielens 10M rating data (§4.3, §4.4, Figures 2 and 3). [[locality-sensitive-hashing|Locality-Sensitive Hashing]] treats hashing for distances and angles in full.

## The distance ranking as the query grows

Scaling the query leaves the dot-product and cosine rankings alone and changes the distance ranking, as the table of invariances shows. How it changes follows from the key: the ranking by distance from $\lambda \vec{q}$ is the ranking by $\lambda\, \vec{q} \cdot \vec{p} - \tfrac{1}{2} \lvert \vec{p} \rvert^2$, in which a long query weights the dot product and a short one weights the length penalty.

**Proposition 6.** Suppose the dot products $\vec{q} \cdot \vec{p}_i$ are all different, and number the stored vectors in decreasing order of dot product. Let

$$\lambda_0 = \max_{i} \frac{\lvert \vec{p}_i \rvert^2 - \lvert \vec{p}_{i+1} \rvert^2}{2\left(\vec{q} \cdot \vec{p}_i - \vec{q} \cdot \vec{p}_{i+1}\right)},$$

the maximum taken over neighbors in that order. Then for every $\lambda > \max(\lambda_0, 0)$ the ranking by distance from $\lambda \vec{q}$ is the ranking by dot product.

**Proof.** A list is in decreasing order of a key exactly when each entry's key exceeds the next entry's. The key of $\vec{p}_i$ exceeds the key of $\vec{p}_{i+1}$ when $\lambda (\vec{q} \cdot \vec{p}_i - \vec{q} \cdot \vec{p}_{i+1}) > \tfrac{1}{2} (\lvert \vec{p}_i \rvert^2 - \lvert \vec{p}_{i+1} \rvert^2)$. The bracket on the left is positive by the numbering, so this holds when $\lambda$ exceeds the ratio in the definition of $\lambda_0$. If $\lambda$ exceeds every such ratio, every neighboring pair is in order. $\blacksquare$

At the other extreme, as $\lambda$ falls to zero the key tends to $-\tfrac{1}{2} \lvert \vec{p} \rvert^2$, and the nearest vectors are the shortest ones, whatever the query. The distance ranking thus runs from "shortest first" for a short query to the dot-product ranking for a long one. The table follows it over all 10,000 queries on the Brown vectors, with each query vector multiplied by $\lambda$.

| $\lambda$ | Ten nearest by distance that are also among the ten largest dot products (mean) |
|---|---|
| 0.01 | 0.00 |
| 0.25 | 0.00 |
| 0.5 | 0.02 |
| 1 | 0.28 |
| 2 | 1.31 |
| 4 | 3.47 |
| 8 | 5.99 |
| 16 | 7.78 |
| 64 | 9.36 |

At $\lambda = 0.01$ the ten nearest vectors are, almost without exception, the ten shortest vectors of the collection other than the query's own (a mean overlap of 9.99 out of 10). Distance between unnormalized vectors therefore depends on the scale of the queries relative to the stored vectors as much as on their directions. An encoder trained with a distance objective, as in the Euclidean ablation of Karpukhin et al. (2020) given in the section on the training objective, is fitted to the distances between its own query and passage vectors, scale included. Vectors produced for another measure and compared by distance afterwards can be ranked largely by their lengths: at $\lambda = 1$, the Brown vectors as they are, the ten nearest share 0.28 words on average with the ten largest dot products, and the distance column for *money* in the first section holds the short vectors.

## What normalization discards

Normalizing a vector keeps its direction and discards its length. Whether that loses anything depends on what the length holds, and that depends on how the vectors were made. The Brown vectors show four things the length can carry or hide: word frequency, a freedom the training leaves open, a bias toward a few retrieved words, and a direction all vectors share.

### The length is information the training put there

The lengths of the Brown vectors are far from arbitrary. Longer vectors belong to more frequent words: the rank correlation between a vector's length and the logarithm of its word's count in the corpus is 0.858. The pattern is not monotone at the top, though. The three shortest vectors are *inquirer*, a word that occurs 13 times, followed by *and* and *the*, the two most frequent words of the corpus. The three longest are *whose*, *against* and *green*; *whose* occurs 251 times. Schakel and Wilson (2015) report the same two forces in word2vec vectors trained on the titles and abstracts of about 29,000 papers from the hep-th section of arXiv: among words used in a consistent context, such as the months, length grows with frequency (§3.2, Table 2), while words used in many different contexts end with short vectors, the frequent stop words most of all (§3.3, Table 3); over the whole vocabulary the trend in length turns from rising to falling near a frequency of 30 (§3.3, Figure 3). They explain the shortening as averaging over contexts that pull a vector in different directions, and propose reading length, together with frequency, as a measure of a word's significance. That is their finding and reading for those vectors; the correlation above is a measurement on these.

Length can carry information here because the factorization fits dot products, not angles. [[word-embeddings|Word Embeddings]] shows that the training objective depends on the vectors only through the products $\vec{w} \cdot \vec{c}$ of a word vector with a context vector. The dot product with a context vector is the quantity the model was fitted to reproduce, and a word vector's length is part of every such product. The cosine between two word vectors is something else, a comparison applied afterwards. Proposition 7 shows how loosely the objective pins it down.

### The same dot products, different cosines

**Proposition 7.** Let $W$ be a matrix whose rows are word vectors and $C$ one whose rows are context vectors, and let $A$ be any invertible $m \times m$ matrix. Replace $W$ by $W A$ and $C$ by $C (A^{-1})^{\mathsf{T}}$. Then every dot product of a word vector with a context vector is unchanged.

**Proof.** The matrix of all such dot products is $W C^{\mathsf{T}}$, and $(W A)\,(C (A^{-1})^{\mathsf{T}})^{\mathsf{T}} = W A A^{-1} C^{\mathsf{T}} = W C^{\mathsf{T}}$. $\blacksquare$

So an objective that depends on the vectors only through $W C^{\mathsf{T}}$ cannot tell $(W, C)$ from $(W A, C (A^{-1})^{\mathsf{T}})$. The cosine between two rows of $W$ can. If $A$ is a rotation, the table of invariances shows the cosines are unchanged. If $A$ stretches the coordinates by different factors, they are not: Problem 5 gives three vectors in the plane whose nearest-neighbor order by cosine reverses when one coordinate is divided by four, while every dot product with a context vector stays exactly as it was.

Steck, Ekanadham and Kallus (2024, §2) make this point for linear matrix-factorization models trained with one of two common penalties. When the penalty falls on the product of the two factors (their eq. 1), any diagonal rescaling of the latent dimensions leaves the objective unchanged and changes the cosines, so the cosine similarities are not unique; in the full-rank case one choice makes every pair of distinct items have cosine 0 (§2.2). When each factor is penalized separately (their eq. 2), the solution is unique up to rotation, and the same diagonal scaling falls on both factors (§2.3). They leave open whether that unique scaling gives the best similarities in practice. The symmetric split of the Brown vectors also puts one scaling on both sides, the square root of the singular values, by construction rather than by a penalty; the parallel with their eq. 2 is the site's.

On the Brown vectors, multiply each of the 100 coordinates of the word vectors by its own factor between one third and three, drawn at random, and divide the same coordinate of the context vectors by it. This was done 30 times, with seeds 1 to 30, and the results are given as a median with quartiles over the 30 rescalings. In every draw the largest change in any word-context dot product over 200 sampled rows is below $10^{-12}$, which is rounding error. The cosine neighbors change a great deal: over 200 sampled queries, a word's ten nearest neighbors before and after share 4.65 [4.46, 4.83] words on average. On a set of human judgments of word relatedness, WordSim-353 (Finkelstein et al., 2002), of which 248 pairs have both words in this vocabulary, the rank correlation between cosine and the human ratings is 0.414 before the rescaling and 0.347 [0.324, 0.369] after. [[word-embeddings|Word Embeddings]] describes that test.

The cosine between the Brown vectors is not meaningless. The factorization used here fixes the symmetric scaling, and with it the cosine agrees with human judgments better than in the 30 rescaled versions. The agreement is a property of that particular choice among solutions that fit the dot products equally well, and it was established by measurement, not by the objective.

### Popular neighbors

Rewarding or penalizing length changes which vectors get retrieved at all. Radovanović, Nanopoulos and Ivanović (2010, §1 and §3) define the **k-occurrences** $N_k(x)$ of a point as the number of other points that have $x$ among their $k$ nearest neighbors, call points with very large $N_k$ **hubs**, and measure the asymmetry of the distribution of $N_k$ by its skewness, the third moment about the mean divided by the cube of the standard deviation. The mean of $N_{10}$ is always 10, since every query names ten neighbors. The table gives the counts for the 10,000 Brown vectors, each taken as a query in turn.

| Measure | Largest $N_{10}$ | Words never retrieved | Skewness of $N_{10}$ | Rank correlation of $N_{10}$ with length |
|---|---|---|---|---|
| Dot product | 526 | 6,756 | 5.8 | 0.80 |
| Cosine | 103 | 55 | 2.1 | 0.31 |
| Distance | 3,076 | 1,875 | 37.2 | −0.75 |

Under the dot product, 6,756 of the 10,000 words are in nobody's top ten, and the word retrieved most often, for 526 queries, is *whose*, the longest vector in the collection. Under distance the hub is *inquirer*, the shortest vector, which is among the ten nearest for 3,076 queries: a vector near the origin is close to every vector that is short. Under the cosine the largest count is 103, for *hauled*, and only 55 words are never retrieved. Radovanović et al. find hubs in synthetic and real high-dimensional data under Euclidean, cosine and other distances, with an exception for cosine on normally distributed data (§3.1), and observe that points closer to the data's mean tend to become hubs, or in real data points closer to the center of their cluster (§4.1, §4.3). The table adds a reading that is the site's: on these vectors, the two measures that see length concentrate retrieval on the extremes of length, the dot product on the longest vectors and distance on the shortest.

### A shared direction

The cosine is blind to length and sensitive to the origin, by the table of invariances. If all vectors share a common component, every cosine is pushed up by it. Mu and Viswanath (2018, §1) observe that every set of published word vectors they tested has a nonzero mean, a common vector with "norm up to a half of the average norm of word vector", and propose subtracting the mean and removing a few dominant directions, about one for every hundred dimensions; they report that the processed vectors do better on word similarity, analogy, categorization, sentence similarity and classification tests. For the Brown vectors the mean vector is short, of length 0.118 against a median vector length of 0.552. The mean cosine between two random words is 0.038, and it falls to 0.003 when the mean vector is subtracted from every vector first. The correlation with WordSim-353 goes from 0.414 to 0.399, so for these vectors centering alone does not help. Why the mean is short here has not been tested. Whether the result of Mu and Viswanath holds for a set of vectors has to be measured on that set.

### What the training objective says about the choice

For a trained retriever the same reasoning gives a rule. The encoder is trained so that a score $s(q, p)$ is high for relevant pairs, and the score is one particular measure of the two vectors. By Theorem 1, a different measure at search time gives a different ranking unless the stored vectors have one length. So the index must use the measure of the training objective, unless the encoder's outputs already have one length, as when the model normalizes its output; then all three measures agree and the cheapest can be used. Normalizing the outputs of a model trained by dot product, after training, changes its ranking.

Both choices are made in practice. The dense passage retriever of Karpukhin et al. (2020, §3.1, eq. 1) scores by the dot product of the two encoders' [CLS] output vectors, with no normalization; [[dense-passage-retrieval|Dense Passage Retrieval]] describes it. In an ablation they trained with negated Euclidean distance instead, and on the Natural Questions development set report top-20 retrieval accuracy of 76.1 with distance against 78.1 with the dot product, both with the softmax loss (Appendix B, Table 6). They state in §5.2 that "L2 performs comparable to dot product, and both of them are superior to cosine", while Table 6 gives no row for cosine, and in §3.1 they describe the ablation as finding that "other similarity functions perform comparably". The model of [[sentence-and-passage-encoders|Sentence and Passage Encoders]] normalizes its output, so its dot products are cosines, and this site's own dense search scores passages by that model's cosine with the query (`app/dense.py`; [[how-this-search-works|How This Search Works]] describes the fusion with BM25F).

Thakur et al. (2021, Appendix H) isolated the effect of the choice. They trained two distilbert-base-uncased models on MS MARCO with identical settings, one scored by cosine and one by dot product, and evaluated both on the datasets of their BEIR benchmark. They report that on every dataset the cosine model's top hits were shorter than the dot-product model's. The length preference is most severe, they write, on TREC-COVID, where about 42,000 of 171,000 documents are a title without an abstract, and there the dot-product model gained most: nDCG@10 was 0.482 for cosine and 0.635 for dot product. On Signal-1M it was 0.261 and 0.243, the other way around, and on FEVER 0.670 and 0.685 (Table 10); on a majority of the other datasets, they write, the dot-product model did worse. Their reading is that with the dot product a longer document can get a longer vector and so a higher score, and that whether this helps depends on whether longer documents are more often relevant in the collection at hand. [[cosine-similarity|Cosine Similarity]] reports the term-vector form of the same pattern: cosine normalization of term vectors favors short documents over long ones, and [[tf-idf-variants|Variants of TF-IDF Weighting]] gives pivoted normalization as the remedy. The parallel between the two is the site's.

## Terms used on this page

- **Similarity measure:** a function of two vectors used to order stored vectors for a query; here the dot product, the cosine or the Euclidean distance.
- **Rank alike for every query:** two measures order every pair of stored vectors the same way, ties included, for every nonzero query.
- **Metric:** a function of two points that is zero exactly for equal points, symmetric, and satisfies the triangle inequality $d(x, z) \le d(x, y) + d(y, z)$.
- **Maximum inner product search (MIPS), nearest neighbor search (NNS), maximum cosine search (MCS):** finding the stored vector with the largest dot product, the smallest Euclidean distance or the largest cosine with the query.
- **Reduction:** a map of the stored vectors and a map of the query under which one search problem's ranking becomes another's.
- **Locality-sensitive hash:** a random hash under which similar points collide more often than dissimilar ones; symmetric when query and stored vectors pass through the same map, asymmetric when they pass through different maps.
- **k-occurrences, hub:** the number of other points that list a point among their $k$ nearest neighbors; a hub is a point with a very large count.
- **Normalizing:** dividing a vector by its length. **Centering:** subtracting the mean vector from every vector.

## Worked problems

These problems are posed on small exact cases in the plane, and are the site's own. Each uses only results proved above or on [[cosine-similarity|Cosine Similarity]], and the script checks every number.

**Problem 1 (three rankings).** Let $\vec{q} = (2, 1)$, $\vec{p}_1 = (4, 2)$, $\vec{p}_2 = (8, 1)$ and $\vec{p}_3 = (2, 2)$. Rank the three stored vectors by dot product, by cosine and by distance. Then normalize them and rank again.

*Solution.* The three measures give three different orders, and after normalization they give one. The dot products are $2 \cdot 4 + 1 \cdot 2 = 10$, $2 \cdot 8 + 1 \cdot 1 = 17$ and $2 \cdot 2 + 1 \cdot 2 = 6$, so the order is $\vec{p}_2, \vec{p}_1, \vec{p}_3$. The squared lengths are $\lvert \vec{q} \rvert^2 = 5$, and 20, 65 and 8 for the stored vectors. The cosines are $10/\sqrt{5 \cdot 20} = 1.000$, $17/\sqrt{5 \cdot 65} = 0.943$ and $6/\sqrt{5 \cdot 8} = 0.949$, so the order is $\vec{p}_1, \vec{p}_3, \vec{p}_2$. The squared distances are $(2-4)^2 + (1-2)^2 = 5$, $(2-8)^2 + (1-1)^2 = 36$ and $(2-2)^2 + (1-2)^2 = 1$, that is, distances 2.236, 6.000 and 1.000, so the order is $\vec{p}_3, \vec{p}_1, \vec{p}_2$.

The longest vector, $\vec{p}_2$, is first by dot product and last by the other two. The shortest, $\vec{p}_3$, is first by distance. The vector $\vec{p}_1$ points exactly along the query and is first by cosine.

After normalization the dot product of each unit vector with the query is $\sqrt{5}$ times its cosine, so the dot-product order is the cosine order $\vec{p}_1, \vec{p}_3, \vec{p}_2$. The distance from the normalized query to each unit vector is $\sqrt{2(1 - \cos\theta)}$: 0.000, 0.338 and 0.320 for $\vec{p}_1, \vec{p}_2, \vec{p}_3$, which again gives $\vec{p}_1, \vec{p}_3, \vec{p}_2$. This is part 1 of Theorem 1 with $L = 1$.

**Problem 2 (both reductions).** For the vectors of Problem 1, (a) append the coordinate of Proposition 1 and verify that distance now ranks as the dot product did; (b) append the coordinate of Proposition 2 and verify that the dot product now ranks as distance did.

*Solution.* (a) The largest squared length is $M^2 = 65$. The appended coordinates are $\sqrt{65 - 20} = \sqrt{45} = 6.708$ for $\vec{p}_1$, $\sqrt{65 - 65} = 0$ for $\vec{p}_2$ and $\sqrt{65 - 8} = \sqrt{57} = 7.550$ for $\vec{p}_3$. The query becomes $(2, 1, 0)$. By the proposition the squared distances are $\lvert \vec{q} \rvert^2 + M^2 - 2\, \vec{q} \cdot \vec{p} = 70 - 20 = 50$, $70 - 34 = 36$ and $70 - 12 = 58$. Directly, for $\vec{p}_1$: $(2-4)^2 + (1-2)^2 + 45 = 50$. The distances are 7.071, 6 and 7.616, so the order is $\vec{p}_2, \vec{p}_1, \vec{p}_3$, the dot-product order of Problem 1. The three distances lie much closer together than the original 2.236, 6.000 and 1.000, which is the cost to an approximate index described in the section on that cost.

(b) The appended coordinates are $-\tfrac{1}{2} \lvert \vec{p} \rvert^2 = -10$, $-32.5$ and $-4$, and the query becomes $(2, 1, 1)$. The dot products are $10 - 10 = 0$, $17 - 32.5 = -15.5$ and $6 - 4 = 2$, so the order is $\vec{p}_3, \vec{p}_1, \vec{p}_2$, the distance order of Problem 1. Each equals $\tfrac{1}{2}(\lvert \vec{q} \rvert^2 - \lvert \vec{q} - \vec{p} \rvert^2)$: $\tfrac{1}{2}(5 - 5) = 0$, $\tfrac{1}{2}(5 - 36) = -15.5$ and $\tfrac{1}{2}(5 - 1) = 2$.

**Problem 3 (the separating query).** Let $\vec{p}_1 = (1, 0)$ and $\vec{p}_2 = (0, 2)$. Their lengths differ, so by Theorem 1 some query is ranked differently by cosine and by dot product. Construct it with the formula in the proof.

*Solution.* The query is $\vec{q} = (1, \tfrac{3}{4})$: the cosine prefers $\vec{p}_1$ and the dot product prefers $\vec{p}_2$. The shorter vector is $\vec{p}_1$, so in the proof's notation $\vec{u}_i = (1, 0)$, $\vec{u}_j = (0, 1)$, $c = \vec{u}_i \cdot \vec{u}_j = 0$ and $r = 1/2$. Then $\delta = (1 + c)(1 - r) / (2(1 - rc)) = (1 \cdot \tfrac{1}{2}) / 2 = \tfrac{1}{4}$, and $\vec{q} = \vec{u}_i + (1 - \delta)\vec{u}_j = (1, \tfrac{3}{4})$, of length $\sqrt{1 + 9/16} = 1.25$. The cosines are $1/1.25 = 0.8$ with $\vec{p}_1$ and $(\tfrac{3}{4} \cdot 2)/(1.25 \cdot 2) = 0.6$ with $\vec{p}_2$. The dot products are 1 with $\vec{p}_1$ and $\tfrac{3}{2}$ with $\vec{p}_2$. The difference of the dot products, $\tfrac{1}{2}$, is $\tfrac{1}{2} \lvert \vec{p}_j \rvert (1 + c)(1 - r) = \tfrac{1}{2} \cdot 2 \cdot 1 \cdot \tfrac{1}{2}$, as the proof computes.

**Problem 4 (how long the query must be).** For the vectors of Problem 1, find all $\lambda > 0$ for which distance from $\lambda \vec{q}$ ranks the stored vectors as the dot product does.

*Solution.* Exactly the values $\lambda > 45/14 \approx 3.214$. In decreasing order of dot product the vectors are $\vec{p}_2, \vec{p}_1, \vec{p}_3$ with dot products 17, 10, 6 and squared lengths 65, 20, 8. By Proposition 6 the first pair is in order when $\lambda > (65 - 20)/(2(17 - 10)) = 45/14$, and the second when $\lambda > (20 - 8)/(2(10 - 6)) = 3/2$. Both hold exactly when $\lambda > 45/14$; for smaller $\lambda$ the first pair is out of order or tied, so the condition is necessary as well. Check with $\lambda = 4$: the query is $(8, 4)$ and the squared distances to $\vec{p}_1, \vec{p}_2, \vec{p}_3$ are 20, 9 and 40, giving $\vec{p}_2, \vec{p}_1, \vec{p}_3$. With $\lambda = 3$ the query is $(6, 3)$ and the squared distances are 5, 8 and 17, giving $\vec{p}_1, \vec{p}_2, \vec{p}_3$, which is not the dot-product order.

**Problem 5 (same dot products, different neighbors).** Three word vectors are $\vec{a} = (1, 1)$, $\vec{b} = (2, 1)$ and $\vec{c} = (1, 3)$, and one context vector is $\vec{x} = (1, 2)$. Divide the first coordinate of every word vector by 4 and multiply the first coordinate of the context vector by 4. Show that every word-context dot product is unchanged and that the nearest neighbor of $\vec{a}$ by cosine changes.

*Solution.* Before the change, $\vec{a}$ is nearer to $\vec{b}$; after it, nearer to $\vec{c}$; and the dot products with the context vector are 3, 4 and 7 both times. The dot products with $\vec{x}$ are $1 + 2 = 3$, $2 + 2 = 4$ and $1 + 6 = 7$. After the change the word vectors are $(\tfrac{1}{4}, 1)$, $(\tfrac{1}{2}, 1)$ and $(\tfrac{1}{4}, 3)$ and the context vector is $(4, 2)$, giving $1 + 2 = 3$, $2 + 2 = 4$ and $1 + 6 = 7$. This is Proposition 7 with $A$ the diagonal matrix with entries $\tfrac{1}{4}$ and 1. The cosines before are $\cos(\vec{a}, \vec{b}) = 3/\sqrt{2 \cdot 5} = 0.949$ and $\cos(\vec{a}, \vec{c}) = 4/\sqrt{2 \cdot 10} = 0.894$, so $\vec{b}$ is the nearer. After, $\cos(\vec{a}, \vec{b}) = (\tfrac{1}{8} + 1)/\sqrt{\tfrac{17}{16} \cdot \tfrac{5}{4}} = 0.976$ and $\cos(\vec{a}, \vec{c}) = (\tfrac{1}{16} + 3)/\sqrt{\tfrac{17}{16} \cdot \tfrac{145}{16}} = 0.987$, so $\vec{c}$ is the nearer. A model fitted only to the dot products with context vectors has no reason to prefer one version over the other.

## A measure is right for the vectors trained with it

Dot product, cosine and Euclidean distance differ only in how they treat the length of a stored vector, and Theorem 1 makes that exact: they rank alike for every query when all stored vectors have one length, and for any two of different lengths a query separates them. The index does not decide among them, since a coordinate or two appended to every vector (with normalization, for cosine) turns any of the three searches into any other, at a cost to approximate search. What decides is what the length holds, and the training puts it there. The Brown vectors were fitted to dot products with context vectors; their lengths track frequency, their word-to-word cosines are one choice among scalings that fit equally well, and the dot product and distance sent 526 and 3,076 queries to the longest and the shortest vector. Karpukhin et al. and Thakur et al. trained each model with the measure it was then searched with; across the BEIR datasets, which measure did better depended on the collection. A measure ranks by what training fixed only when it is the measure the training used, or when the vectors all have one length, and any other comparison has to earn its place by measurement. These conclusions rest on proofs and on one set of 10,000 word vectors from a corpus of about a million words; unit vectors from a normalized encoder show none of the disagreement.

Four pages take the subject further. [[sentence-and-passage-encoders|Sentence and Passage Encoders]] turns a sequence of words into one vector, normalized, so that the three measures agree. [[contrastive-training-for-retrieval|Contrastive Training for Retrieval]] trains such vectors so that the measure is high for relevant pairs. [[nearest-neighbor-search-in-high-dimensions|Nearest Neighbor Search in High Dimensions]] begins the search without comparing the query with every stored vector, and [[locality-sensitive-hashing|Locality-Sensitive Hashing]] builds one such index for distances and angles.

## References

- Bachrach, Y., Finkelstein, Y., Gilad-Bachrach, R., Katzir, L., Koenigstein, N., Nice, N., and Paquet, U. (2014). Speeding up the Xbox recommender system using a Euclidean transformation for inner-product spaces. In *Proceedings of the 8th ACM Conference on Recommender Systems (RecSys 2014)*, 257–264. Authors' version from Microsoft Research.
- Finkelstein, L., Gabrilovich, E., Matias, Y., Rivlin, E., Solan, Z., Wolfman, G., and Ruppin, E. (2002). Placing search in context: The concept revisited. *ACM Transactions on Information Systems*, 20(1), 116–131.
- Karpukhin, V., Oğuz, B., Min, S., Lewis, P., Wu, L., Edunov, S., Chen, D., and Yih, W. (2020). Dense passage retrieval for open-domain question answering. In *Proceedings of EMNLP 2020*, 6769–6781. arXiv:2004.04906.
- Mu, J., and Viswanath, P. (2018). All-but-the-top: Simple and effective postprocessing for word representations. In *International Conference on Learning Representations (ICLR 2018)*. arXiv:1702.01417.
- Neyshabur, B., and Srebro, N. (2015). On symmetric and asymmetric LSHs for inner product search. In *Proceedings of the 32nd International Conference on Machine Learning*, PMLR 37, 1926–1934. arXiv:1410.5518; read in version 3 of the arXiv paper.
- Radovanović, M., Nanopoulos, A., and Ivanović, M. (2010). Hubs in space: Popular nearest neighbors in high-dimensional data. *Journal of Machine Learning Research*, 11, 2487–2531.
- Schakel, A. M. J., and Wilson, B. J. (2015). Measuring word significance using distributed representations of words. arXiv:1508.02297.
- Shrivastava, A., and Li, P. (2014). Asymmetric LSH (ALSH) for sublinear time maximum inner product search (MIPS). In *Advances in Neural Information Processing Systems 27*, 2321–2329. arXiv:1405.5869; sections, equation and theorem numbers follow version 1 of the arXiv paper.
- Steck, H., Ekanadham, C., and Kallus, N. (2024). Is cosine-similarity of embeddings really about similarity? In *Companion Proceedings of the ACM Web Conference 2024 (WWW '24)*, 887–890. Read here in its arXiv version, arXiv:2403.05440.
- Thakur, N., Reimers, N., Rücklé, A., Srivastava, A., and Gurevych, I. (2021). BEIR: A heterogeneous benchmark for zero-shot evaluation of information retrieval models. In *Proceedings of the NeurIPS 2021 Datasets and Benchmarks Track*. arXiv:2104.08663; read in version 4 of the arXiv paper, whose Table 2 agrees with the published version.
