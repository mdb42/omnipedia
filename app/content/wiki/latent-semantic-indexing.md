---
title: Latent Semantic Indexing
summary: Retrieval in a space of latent dimensions found by the singular value decomposition. Low-rank approximation and the Eckart–Young theorem, the textbook's five-term example, folding queries and new documents into the reduced space, an experiment on Cranfield in which LSI beat BM25 though not for the usual reason, and LSI's costs and limits.
tags: information retrieval, topic modeling, LSI, linear algebra
topic: topic-modeling
---

In the six documents of [[what-is-topic-modeling|what is topic modeling]], $d_2$ says *boat ocean* and $d_3$ says only *ship*. They share no term, so their cosine in the [[vector-space-model|vector space model]] is 0, though the collection uses *ship*, *boat* and *ocean* together. Can plain linear algebra, with no thesaurus and no probabilities, turn that pattern of use into a space where $d_2$ and $d_3$ are close?

**Latent semantic indexing** (LSI), also called latent semantic analysis (LSA), was the first topic model, though it predates the name. Deerwester, Dumais, Furnas, Landauer, and Harshman (1990) proposed it to address the vocabulary problem: queries and relevant documents often use different words for the same thing. LSI replaces the thousands of term dimensions of the vector space model with a few hundred dimensions found by a matrix factorization, in which terms that occur in similar documents lie close together. Queries and documents are then compared by [[cosine-similarity|cosine similarity]] in the smaller space.

First we build the singular value decomposition from an eigendecomposition, and see why keeping its largest parts gives the best small approximation. Then we work every step by hand on the six documents, up to a folded-in query. Finally we test LSI on Cranfield, where it beat BM25 for an unexpected reason. The article follows Manning, Raghavan, and Schütze (2008, chapter 18), and is the course's home for the SVD and low-rank approximation.

## The singular value decomposition

Write the collection as an $M \times N$ **term-document matrix** $C$. It has one row for each of $M$ terms and one column for each of $N$ documents, holding term counts or [[tf-idf|TF-IDF]] weights. Every matrix has a **singular value decomposition** (SVD):

$$C = U \Sigma V^{\mathsf{T}}.$$

- $U$ is an $M \times r$ matrix whose columns are orthonormal: one row for each term, one column for each of $r$ dimensions, where $r$ is the rank of $C$.
- $\Sigma$ is an $r \times r$ diagonal matrix of **singular values** $\sigma_1 \ge \sigma_2 \ge \dots \ge \sigma_r > 0$.
- $V^{\mathsf{T}}$ is an $r \times N$ matrix with orthonormal rows: one column for each document.

The columns of $U$ are eigenvectors of $CC^{\mathsf{T}}$, the term co-occurrence matrix. Its entry for two terms measures how often they appear in the same documents. The columns of $V$ are eigenvectors of $C^{\mathsf{T}}C$, the document similarity matrix. The singular values are the square roots of their shared eigenvalues. (An eigenvector is a direction a matrix only stretches; [[pagerank|PageRank]] is the course's home for them.) Each dimension is a pattern of co-occurrence: a direction in term space along which documents vary together. Its $\sigma_k^2$ is its share of the squared Frobenius norm of $C$, a measure of how much of the collection it accounts for.

### Where the decomposition comes from

The SVD can be built from an eigendecomposition, and doing so explains every claim in the previous paragraph. Here is the plan: the symmetric matrix $C^{\mathsf{T}}C$ has orthonormal eigenvectors, the document patterns $v_k$; sending each through $C$ gives a term pattern $u_k$; and we check that these are orthonormal too and rebuild $C$.

1. **Start from $C^{\mathsf{T}}C$.** This $N \times N$ matrix is symmetric, and it is positive semidefinite, since $x^{\mathsf{T}} C^{\mathsf{T}} C x = \|Cx\|^2 \ge 0$ for every $x$. A symmetric matrix has a full set of orthonormal eigenvectors $v_1, \dots, v_N$ (the spectral theorem), and positive semidefiniteness makes their eigenvalues $\lambda_1 \ge \lambda_2 \ge \dots \ge 0$. Exactly $r$ of them are positive.
2. **Define the singular values and the left vectors.** For each $k \le r$, set $\sigma_k = \sqrt{\lambda_k}$ and $u_k = C v_k / \sigma_k$.
3. **Check that the $u_k$ are orthonormal.** $u_j^{\mathsf{T}} u_k = v_j^{\mathsf{T}} C^{\mathsf{T}} C v_k / (\sigma_j \sigma_k) = \lambda_k\, v_j^{\mathsf{T}} v_k / (\sigma_j \sigma_k)$, which is 1 when $j = k$ and 0 otherwise.
4. **Check that they are eigenvectors of $CC^{\mathsf{T}}$.** $CC^{\mathsf{T}} u_k = C (C^{\mathsf{T}} C v_k)/\sigma_k = \lambda_k C v_k / \sigma_k = \sigma_k^2 u_k$. So $CC^{\mathsf{T}}$ and $C^{\mathsf{T}}C$ share their nonzero eigenvalues.
5. **Assemble.** Step 2 says $C v_k = \sigma_k u_k$, or $C V_r = U \Sigma$ for the first $r$ columns. The remaining eigenvectors have $\lambda = 0$, so $\|C v\|^2 = 0$ and $Cv = 0$: $C$ sends them to nothing. Since the $v_k$ form an orthonormal basis, $C = C \sum_k v_k v_k^{\mathsf{T}} = \sum_{k \le r} \sigma_k u_k v_k^{\mathsf{T}} = U \Sigma V^{\mathsf{T}}$.

The last line is worth keeping in view. The SVD writes $C$ as a sum of $r$ **rank-one layers**, each an outer product of a term pattern $u_k$ and a document pattern $v_k$, weighted by $\sigma_k$:

$$C = \sigma_1 u_1 v_1^{\mathsf{T}} + \sigma_2 u_2 v_2^{\mathsf{T}} + \dots + \sigma_r u_r v_r^{\mathsf{T}}.$$

The layers are orthogonal to each other as matrices: the entrywise product of two different layers sums to zero, because $u_j^{\mathsf{T}} u_k = 0$. Each has squared Frobenius norm $\sigma_k^2$. So the squared Frobenius norm of $C$, the sum of its squared entries, is $\sigma_1^2 + \dots + \sigma_r^2$, and $\sigma_k^2$ is literally the part of it that layer $k$ carries. For a 0/1 matrix, that sum is just the number of ones.

**Check your understanding.** The six documents give a $5 \times 6$ matrix. At most how many layers can its SVD have, and what does that say about $C^{\mathsf{T}}C$?

At most five, since the rank $r$ cannot exceed the number of rows. Each layer needs a positive eigenvalue of $C^{\mathsf{T}}C$, so that $6 \times 6$ matrix has at least one zero eigenvalue. The worked example below finds exactly five layers.

If every layer carries a definite share of the matrix, what happens when we keep only the biggest ones?

## Low-rank approximation

LSI keeps only the $k$ largest singular values and discards the rest:

$$C_k = U_k \Sigma_k V_k^{\mathsf{T}},$$

where $U_k$ and $V_k$ keep the first $k$ columns. In the layer picture, $C_k$ is the sum of the first $k$ layers. Here is the idea in one sentence: since the layers carry separate, additive shares of the matrix, dropping the smallest ones loses the least. The **Eckart–Young theorem** (Eckart and Young, 1936) makes this exact. It states that $C_k$ is the best possible approximation of $C$ by a matrix of rank $k$. Of all such matrices, it has the smallest Frobenius error, the square root of the sum of squared differences in every entry, and that error is $\sqrt{\sigma_{k+1}^2 + \dots + \sigma_r^2}$.

The value of the error follows from the layers directly. $C - C_k$ is the sum of the discarded layers, which are mutually orthogonal, so its squared norm is the sum of their squared norms, $\sigma_{k+1}^2 + \dots + \sigma_r^2$. The harder part of the theorem is that no other rank-$k$ matrix does better. That needs a separate argument; the worked example below checks it numerically.

Manning, Raghavan, and Schütze (2008, §18.3) write the minimum Frobenius error as $\sigma_{k+1}$ alone. That value is the error in a different norm, the spectral norm: the largest factor by which $C - C_k$ stretches any vector. $C_k$ is optimal in that norm too. The Frobenius error is the larger quantity above, which equals $\sigma_{k+1}$ only when $k = r - 1$, and the example below shows the difference.

**Check your understanding.** In the example below, the five singular values are 2.16, 1.59, 1.28, 1.00 and 0.39. What is the Frobenius error of the best rank-4 approximation, and does the textbook's $\sigma_{k+1}$ agree with it there?

Only the fifth layer is discarded, so the error is $\sigma_5 = 0.394$, and the two statements coincide because $k = r - 1$. At every smaller $k$ the Frobenius error is larger.

The approximation is not the goal in itself. Deerwester and colleagues argued that the discarded dimensions are mostly noise: the accidental choices of particular words by particular authors. The kept dimensions, they argued, capture the structure of association among terms. Forcing documents into $k$ dimensions makes documents that use related words similar even if they share none, because related words load on the same dimensions. Typical values of $k$ are a few hundred.

The six documents show it at work.

## A worked example

Manning, Raghavan, and Schütze (2008, §18.4) use the five terms and six documents of [[what-is-topic-modeling|what is topic modeling]]:

| | $d_1$ | $d_2$ | $d_3$ | $d_4$ | $d_5$ | $d_6$ |
|---|---|---|---|---|---|---|
| ship | 1 | 0 | 1 | 0 | 0 | 0 |
| boat | 0 | 1 | 0 | 0 | 0 | 0 |
| ocean | 1 | 1 | 0 | 0 | 0 | 0 |
| voyage | 1 | 0 | 0 | 1 | 1 | 0 |
| trip | 0 | 0 | 0 | 1 | 0 | 1 |

The same matrix is used throughout the topic: [[probabilistic-latent-semantic-analysis|pLSA]] and [[latent-dirichlet-allocation|LDA]] are fitted to it in their articles. The steps below compute everything by hand, to the precision shown. The values come from `lsi_walkthrough.py` in `tools/experiments/topics/`, rounded to two or three decimals.

### Step 1: the co-occurrence matrix and its eigenvalues

$CC^{\mathsf{T}}$ counts, for each pair of terms, the documents that contain both. Its diagonal holds each term's document frequency:

| | ship | boat | ocean | voyage | trip |
|---|---|---|---|---|---|
| ship | 2 | 0 | 1 | 1 | 0 |
| boat | 0 | 1 | 1 | 0 | 0 |
| ocean | 1 | 1 | 2 | 1 | 0 |
| voyage | 1 | 0 | 1 | 3 | 1 |
| trip | 0 | 0 | 0 | 1 | 2 |

*ship* and *boat* never occur in the same document, so their entry is 0. Both co-occur with *ocean*, and that indirect link is what LSI will exploit. The eigenvalues of this matrix are 4.676, 2.542, 1.626, 1.000, and 0.155. They sum to 10, the trace, which is the number of ones in $C$. Their square roots are the singular values:

$$\sigma_1 = 2.16, \quad \sigma_2 = 1.59, \quad \sigma_3 = 1.28, \quad \sigma_4 = 1.00, \quad \sigma_5 = 0.39.$$

$C^{\mathsf{T}}C$, which is $6 \times 6$, has the same five nonzero eigenvalues and one zero, because six documents in a five-term space cannot be linearly independent.

### Step 2: the three factors

$U$ has one row per term and one column per dimension:

| | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| ship | 0.44 | −0.30 | 0.57 | −0.58 | 0.25 |
| boat | 0.13 | −0.33 | −0.59 | 0.00 | 0.73 |
| ocean | 0.48 | −0.51 | −0.37 | 0.00 | −0.61 |
| voyage | 0.70 | 0.35 | 0.15 | 0.58 | 0.16 |
| trip | 0.26 | 0.65 | −0.41 | −0.58 | −0.09 |

$V^{\mathsf{T}}$ has one row per dimension and one column per document:

| | $d_1$ | $d_2$ | $d_3$ | $d_4$ | $d_5$ | $d_6$ |
|---|---|---|---|---|---|---|
| 1 | 0.75 | 0.28 | 0.20 | 0.45 | 0.33 | 0.12 |
| 2 | −0.29 | −0.53 | −0.19 | 0.63 | 0.22 | 0.41 |
| 3 | 0.28 | −0.75 | 0.45 | −0.20 | 0.12 | −0.33 |
| 4 | 0.00 | 0.00 | −0.58 | 0.00 | 0.58 | −0.58 |
| 5 | −0.53 | 0.29 | 0.63 | 0.19 | 0.41 | −0.22 |

The sign of each dimension is arbitrary: flipping both $u_k$ and $v_k$ leaves the product unchanged. The textbook prints the first and fourth columns of $U$ (and rows of $V^{\mathsf{T}}$) with the opposite signs. Here each dimension is oriented so that *voyage* has a nonnegative entry. That makes the first dimension entirely positive.

The squared singular values divide the matrix's squared norm of 10 among the dimensions: 46.8, 25.4, 16.3, 10.0, and 1.6 percent. The first two dimensions carry 72.2 percent.

### Step 3: the layers, and the rank-2 matrix

The first layer, $\sigma_1 u_1 v_1^{\mathsf{T}}$, is an all-positive matrix. It gives each entry roughly "how active this term is, times how long this document is"; its largest entry is 1.14, for *voyage* in $d_1$. The second layer adds the first contrast. It is positive where a sea term meets a sea document or a travel term meets a travel document, and negative across the divide. For example, it adds $+0.43$ for *ocean* in $d_2$ and $-0.54$ for *trip* in $d_2$. Their sum is $C_2$:

{{figure: rank-two-matrix.svg | The original counts beside the rank-2 approximation. Notice that no entry of C2 is exactly 0 or 1. The outlined cells show the synonymy effect: d3 contains only "ship", yet C2 gives it 0.16 of "boat" and 0.36 of "ocean", because those terms load on the same two dimensions as "ship". Negative entries, such as −0.39 for "trip" in d2, have no meaning as counts.}}

The Frobenius error of $C_2$ is 1.668, and $\sqrt{1.275^2 + 1.000^2 + 0.394^2} = 1.668$, as the layer argument says. The error by rank falls as 2.307, 1.668, 1.075, 0.394, and 0 for $k = 1$ to 5. The spectral norm of $C - C_2$ is 1.275, which is $\sigma_3$, the value in the textbook's statement of the theorem.

To check that no rank-2 matrix does better, two experiments were run:

- Keeping any other pair of dimensions gives a larger error: 1.923 for the first and third, and up to 2.974 for the fourth and fifth.
- Minimizing $\|C - AB\|_F$ over all $5 \times 2$ matrices $A$ and $2 \times 6$ matrices $B$ by gradient descent, from 30 random starts, ended at 1.668 every time, never lower.

### Step 4: coordinates in two dimensions

Keeping $k = 2$ places each document at a point in a plane. Its coordinates are its column of $\Sigma_2 V_2^{\mathsf{T}}$, which equals $U_2^{\mathsf{T}} C$:

| | $d_1$ | $d_2$ | $d_3$ | $d_4$ | $d_5$ | $d_6$ |
|---|---|---|---|---|---|---|
| Dimension 1 | 1.62 | 0.60 | 0.44 | 0.97 | 0.70 | 0.26 |
| Dimension 2 | −0.46 | −0.84 | −0.30 | 1.00 | 0.35 | 0.65 |

Terms get coordinates the same way, as the rows of $U_2 \Sigma_2$: *ship* (0.95, −0.47), *boat* (0.28, −0.53), *ocean* (1.03, −0.81), *voyage* (1.52, 0.56), *trip* (0.57, 1.03).

{{figure: latent-plane.svg | The example in the two-dimensional LSI space. Dimension 1 measures overall weight; dimension 2 separates the sea (below the axis) from travel (above). Documents point in the direction of the terms they contain. Notice that d2 ("boat ocean") and d3 ("ship") point almost the same way although they share no term. The folded-in query "boat ocean" (dashed) has the same direction as d2.}}

Back to the question of the opening. The second dimension separates the sea (negative: *ship*, *boat*, *ocean*) from travel (positive: *voyage*, *trip*). Documents $d_2$ (*boat ocean*) and $d_3$ (*ship*) share no term, and their cosine in the original space is 0. In the reduced space it is 0.94, because *ship*, *boat*, and *ocean* co-occur and so load on the same dimensions. The same happens to the terms. *ship* and *boat* never appear together, and the cosine of their rows of $C$ is 0. The cosine of their two-dimensional coordinates is 0.81.

**Check your understanding.** *ship* and *trip* never appear together either, and the cosine of their rows of $C$ is also 0. Will LSI bring them close, as it did *ship* and *boat*?

No. Their two-dimensional cosine is 0.04. The second dimension puts *ship* on the sea side and *trip* on the travel side, and that contrast cancels nearly all the overlap the first dimension gives them: from their coordinates above, the first dimension contributes $0.95 \times 0.57 = 0.54$ to their dot product and the second $-0.47 \times 1.03 = -0.49$. Their one indirect link, through *voyage*, is outweighed.

The reduction moves every pair of documents, not only the ones with no shared terms:

| Pair | Shared terms | Cosine, original space | Cosine, 2 dimensions |
|---|---|---|---|
| $d_2, d_3$ | none | 0.00 | 0.94 |
| $d_1, d_3$ | ship | 0.58 | 0.95 |
| $d_1, d_2$ | ocean | 0.41 | 0.78 |
| $d_5, d_6$ | none | 0.00 | 0.75 |
| $d_4, d_6$ | trip | 0.71 | 0.93 |
| $d_2, d_6$ | none | 0.00 | −0.53 |

Pairs within one side of the sea/travel divide move closer, whether or not they share a word. Pairs across it move apart, to negative cosines that no pair of count vectors can have. $d_1$, which mixes *ship* and *ocean* with *voyage*, sits between the two groups.

A query, though, arrives as words. How does it get a position in the plane?

## Queries and new documents

A query is a vector $\vec{q}$ in term space, so it must be mapped into the reduced space before it can be compared with documents. Here is the idea: the matrix that carries each document to its reduced coordinates can carry a query too, and it comes from the decomposition itself.

Multiply $C = U \Sigma V^{\mathsf{T}}$ on the left by $U_k^{\mathsf{T}}$. Because the columns of $U$ are orthonormal, $U_k^{\mathsf{T}} U$ is the identity on the first $k$ dimensions and zero on the rest. So $U_k^{\mathsf{T}} C = \Sigma_k V_k^{\mathsf{T}}$, and therefore $V_k^{\mathsf{T}} = \Sigma_k^{-1} U_k^{\mathsf{T}} C$. Each column of $C$, a document in term space, is sent to its column of $V_k^{\mathsf{T}}$ by the matrix $\Sigma_k^{-1} U_k^{\mathsf{T}}$. The same map applies to the query:

$$\vec{q}_k = \Sigma_k^{-1} U_k^{\mathsf{T}} \vec{q}.$$

Documents are then ranked by the cosine between $\vec{q}_k$ and their columns of $V_k^{\mathsf{T}}$.

### The query *boat ocean*

The query vector is $\vec{q} = (0, 1, 1, 0, 0)$ in the term order *ship, boat, ocean, voyage, trip*.

**Check your understanding.** Before computing anything: where in the plane must this query land?

On $d_2$'s point: the query vector equals $d_2$'s column of $C$, and the same matrix maps both. The projection takes the *boat* and *ocean* entries of each column of $U_2$:

$$U_2^{\mathsf{T}} \vec{q} = \begin{pmatrix} 0.129 + 0.476 \\ -0.331 - 0.511 \end{pmatrix} = \begin{pmatrix} 0.605 \\ -0.843 \end{pmatrix}, \qquad \vec{q}_2 = \Sigma_2^{-1} U_2^{\mathsf{T}} \vec{q} = \begin{pmatrix} 0.605 / 2.163 \\ -0.843 / 1.594 \end{pmatrix} = \begin{pmatrix} 0.280 \\ -0.528 \end{pmatrix}.$$

This is $d_2$'s column of $V_2^{\mathsf{T}}$, as predicted. The query's cosines with the six documents are:

| | $d_1$ | $d_2$ | $d_3$ | $d_4$ | $d_5$ | $d_6$ |
|---|---|---|---|---|---|---|
| Original space | 0.41 | 1.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| LSI, scaled by $\Sigma_2^{-1}$ | 0.75 | 1.00 | 0.94 | −0.45 | −0.11 | −0.71 |
| LSI, unscaled | 0.78 | 1.00 | 0.94 | −0.18 | 0.16 | −0.53 |

In the original space the query matches only $d_1$ and $d_2$. In the reduced space, $d_3$, which contains only *ship*, scores 0.94 and ranks second. It comes ahead of $d_1$, which contains *ocean* itself. That is the synonymy effect LSI was designed for: a document retrieved for a query with which it shares no term.

The table above used the unscaled coordinates $U_k^{\mathsf{T}}\vec{x} = \Sigma_k V_k^{\mathsf{T}}$, while the query formula uses coordinates scaled by $\Sigma_k^{-1}$. In this example the cosine of $d_2$ and $d_3$ is 0.94 either way, but other values differ. With scaling, all three travel documents score below zero; without it, $d_5$ scores slightly above.

Whether to scale by $\Sigma_k^{-1}$, by $\Sigma_k$, or not at all is a choice the theory does not settle. It matters in practice, as the Cranfield experiment below shows. Without scaling, $U_k^{\mathsf{T}}\vec{x}$ is simply the projection of a vector onto the subspace spanned by the first $k$ dimensions, and every dimension keeps the weight it has in the data. Scaling by $\Sigma_k^{-1}$ gives every dimension equal weight, which magnifies the weaker ones.

### Folding in documents

A new document can be **folded in** the same way, mapped into the existing space without recomputing the SVD. A new document *boat trip*, for instance, gets the unscaled coordinates $U_2^{\mathsf{T}} \vec{x} = (0.129 + 0.263,\ -0.331 + 0.647) = (0.39, 0.32)$. That lies between the sea and travel groups, as a document with one word from each should. Folding in is cheap, but the dimensions do not change to reflect the new documents, so after many additions the SVD must be recomputed. Terms that are new to the collection are simply dropped, since they have no row in $U$ (Manning, Raghavan, and Schütze, 2008, §18.4).

Whether this helps real searches takes a test collection to show.

## An experiment on Cranfield

LSI was tested on the Cranfield collection of 1,400 aerodynamics abstracts and 225 queries, with the text processing of [[comparing-ranking-models|comparing ranking models]]. Documents and queries were weighted by logarithmic term frequency times IDF and normalized to unit length. That gives a $4{,}803 \times 1{,}400$ term-document matrix. The baseline is cosine similarity in the full space with the same weights.

| Method | MAP | P@10 |
|---|---|---|
| Cosine, full space | 0.265 | 0.211 |
| LSI, $k = 50$ | 0.321 | 0.247 |
| LSI, $k = 100$ | 0.354 | 0.261 |
| LSI, $k = 200$ | 0.353 | 0.270 |
| LSI, $k = 300$ | 0.334 | 0.257 |
| LSI, $k = 500$ | 0.310 | 0.240 |
| LSI, $k = 800$ | 0.287 | 0.228 |
| [[okapi-bm25|BM25]], for comparison | 0.307 | |

These LSI runs project without scaling. Scaling by $\Sigma_k^{-1}$, as in the textbook's formula, did worse at every $k$: for example 0.327 at $k = 100$ and 0.170 at $k = 800$. The likely reason is that it inflates the weakest dimensions, which are the noisiest. The first 100 of the 1,398 dimensions hold 30.8 percent of the squared Frobenius norm, and the first 500 hold 72.5 percent. Even a good reduction discards most of the matrix.

{{figure: cranfield-spectrum.svg | The singular values of the Cranfield matrix (left, on a log scale of k) and the share of the squared Frobenius norm kept by the first k dimensions (right). Notice that after a large first value the spectrum declines slowly with no clear elbow, so there is no natural place to cut it. The best retrieval, at k = 100, keeps less than a third of the matrix.}}

The spectrum explains why the choice of $k$ has to be made empirically. In the five-term example, two dimensions held 72 percent of the matrix. Cranfield's largest singular value, 8.14, stands apart because every column has unit length and positive entries. So the first dimension mostly records the average document. After it, the values fall slowly, from 3.81 for the second to 1.54 for the hundredth and 0.96 for the five-hundredth. Keeping half of the squared norm takes 241 dimensions, and keeping 90 percent takes 868. At $k = 100$ the approximation's error is 83 percent of the norm of $C$ itself. Retrieval improved anyway. What LSI discards, then, is not uniformly noise, but much of what it keeps is the part that matters for ranking.

Every value of $k$ tested beat the full-space cosine. Every value from 50 to 500 also beat BM25, the strongest model in [[comparing-ranking-models|comparing ranking models]], though at $k = 500$ only barely. At $k = 100$, LSI was better than BM25 on 142 of the 225 queries, and a randomization test gave $p < 0.0001$. The best $k$ was chosen on the same queries it is reported on, which slightly overstates it, but the gain does not depend on a single lucky choice. Mixing the full-space and LSI scores did no better than LSI alone.

### Where the gain came from

The usual explanation for LSI is that it retrieves relevant documents that share no words with the query, as $d_3$ was retrieved for *boat ocean* above.

**Check your understanding.** LSI at $k = 100$ returned 2,250 top-ten results for the 225 queries. If the usual explanation were the source of its gain, what would many of those results have in common?

They would share no term with their query. In fact just one of the 2,250 did, and it was not relevant. Relevant documents with no shared term are rare on Cranfield to begin with: only 61 of the 1,612 relevant query-document pairs share no term at all. LSI improved the ranking among documents that already matched.

A plausible reading is that the projection changes how much each match counts. In the full space, a match on a rare term that happens to appear in the query carries a large IDF weight, even if the document is about something else. In the reduced space, a term counts through the dimensions it loads on. A match on terms central to the query's subject, and supported by the document's other terms, then counts for more than an isolated match.

The worked example shows the same effect at small scale. In $C_2$, $d_1$'s weight for *ship* fell from 1 to 0.85 while $d_3$ gained weight for *ocean*, because each document's entries were pulled toward the pattern of its dimension. This is a form of smoothing. It is related in spirit to [[pseudo-relevance-feedback|pseudo-relevance feedback]], which also raised MAP on Cranfield, from 0.307 to 0.324, by using the vocabulary of documents that match well.

Cranfield is small and confined to one field, where patterns of co-occurrence are strong and consistent. On larger and more varied collections, results have been more modest. Dumais's experiments on TREC found the following (Dumais, 1993, 1995; Manning, Raghavan, and Schütze, 2008, §18.4):

- LSI achieved precision at or above that of the median participant.
- Its best routing run had the top score on about a fifth of the topics.
- It was reported slightly better on average than standard vector space retrieval, at about 350 dimensions.

The textbook also notes cases where it fell short of conventional indexing.

## Common misreadings

- **"LSI finds synonyms."** It finds terms with similar co-occurrence patterns. *ship* and *boat* end up close because both appear with *ocean*, a second-order association: they never appear together. Terms that are true synonyms but appear in different contexts are not brought together. Terms that merely appear in the same contexts are brought together, whether or not they mean the same thing: *voyage* and *trip* in this example, or a company's name and its product.
- **"Each dimension is a topic."** Only the first dimension is all of one sign. Every later dimension is a contrast, with positive weights for some terms and negative weights for others. It is the combination of dimensions, not any one of them, that places a document. Here the second dimension happens to be readable as sea against travel; in a real collection most are not.
- **"The approximation removes noise, so a smaller error is better."** The rank-$k$ approximation is the best fit to the data, but retrieval is not fitting. On Cranfield, $k = 800$ fits the matrix far better than $k = 100$ and retrieves worse.

## Costs and limits

- **Computation.** The SVD of a large term-document matrix is expensive. The reduced document vectors are dense, so the efficient sparse [[inverted-index|inverted index]] no longer applies. Each query must be compared with every document's $k$-dimensional vector.
- **Updates.** Folding in new documents degrades the space over time, and recomputing the SVD for a changing collection is costly.
- **Interpretation.** LSI dimensions are contrasts, with positive and negative entries, not topics. In Reuters, one LSI dimension had dividend announcements at one end and earnings tables at the other. Documents can have negative coordinates, and $C_k$ negative entries, which have no natural meaning.
- **Statistical basis.** Minimizing squared error implicitly assumes that word counts vary with Gaussian noise, a poor fit for counts that are mostly zero. [[probabilistic-latent-semantic-analysis|Probabilistic latent semantic analysis]] was proposed to put the same idea on a probabilistic footing suited to counts.

The same decomposition, applied to a centered data matrix, underlies [[principal-component-analysis|principal component analysis]].

The experiments are `iir_lsi.py`, `lsi_walkthrough.py`, `cranfield_lsi.py`, and `cranfield_spectrum.py` in `tools/experiments/topics/` in the site repository. The figures are drawn by `tools/figures/latent-semantic-indexing.py`.

## What we have learned

The SVD writes the term-document matrix as a sum of rank-one layers, and keeping the largest $k$ gives the best rank-$k$ approximation. On the six documents, two layers separate the sea from travel, lift the cosine of $d_2$ and $d_3$ from 0 to 0.94, and let the query *boat ocean* retrieve $d_3$. On Cranfield, LSI at $k = 100$ raised MAP from 0.265 to 0.354, past BM25, almost entirely by reranking documents that already matched.

What LSI cannot do is say what its numbers mean: its coordinates and approximate counts go negative. Can the same factorization be written as a probability model, with topics that are distributions and mixtures that are proportions? [[probabilistic-latent-semantic-analysis|Probabilistic latent semantic analysis]] does that.

## References

- Deerwester, S., Dumais, S. T., Furnas, G. W., Landauer, T. K., and Harshman, R. (1990). Indexing by latent semantic analysis. *Journal of the American Society for Information Science*, 41(6), 391–407.
- Dumais, S. T. (1993). LSI meets TREC: A status report. In *Proceedings of the First Text REtrieval Conference (TREC-1)*, 137–152. NIST Special Publication 500-207.
- Dumais, S. T. (1995). Latent semantic indexing (LSI): TREC-3 report. In *Proceedings of the Third Text REtrieval Conference (TREC-3)*, 219–230. NIST Special Publication 500-225.
- Eckart, C., and Young, G. (1936). The approximation of one matrix by another of lower rank. *Psychometrika*, 1(3), 211–218.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 18. Cambridge University Press.
