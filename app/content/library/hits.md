---
title: HITS: Hubs and Authorities
summary: Kleinberg's hyperlink-induced topic search, which scores each page of a link graph for one query as an authority and as a hub. The root set and base set, the two mutually reinforcing updates, the proof that the rescaled iteration converges to principal eigenvectors of MᵀM and MMᵀ and what happens when the largest eigenvalue is repeated, the link to the singular value decomposition, and the five-page web computed to convergence and solved exactly. Then the comparison with PageRank, topic drift, the tightly knit community effect on a 16-page graph, and SALSA. Worked problems adapted from Manning, Raghavan and Schütze.
tags: information retrieval, link analysis, HITS, hubs and authorities, web search
parent: web-crawling
---

HITS (Kleinberg, 1999) scores each page of a query's link graph as an authority and as a hub, alternating $x \leftarrow M^{\mathsf{T}}y$ and $y \leftarrow Mx$ ($M$ the adjacency matrix) with rescaling. From a positive start the iteration converges at a rate set by the ratio of the next distinct eigenvalue of $M^{\mathsf{T}}M$ to the largest. If the largest is not repeated, the limits are the principal eigenvectors of $M^{\mathsf{T}}M$ and $MM^{\mathsf{T}}$, the first singular vectors of $M$; otherwise they depend on the start. On the five-page web, with scores summing to 1, $C$ gets authority 0.5774 and $A$, first under PageRank, 0. Limits: HITS has no teleportation; it can drift to a topic broader than the query, and on a constructed 16-page graph a small, fully interlinked community takes all the authority.

On a small web of five pages, PageRank ranks first a page that only one other page links to. That page, $A$, has a single in-link, from $C$, and $C$ links nowhere else, so $C$ passes $A$ everything it has. Page $C$, linked from three pages, comes second. A reader might prefer $C$ as the best source, and might also want a second list: the pages that are good places to start because they point to the good sources. Page $D$ is one. Nothing links to it, so PageRank ranks it last, yet its one link goes to $C$. The method on this page gives every page one score for each question. On the five-page web it makes $C$ the leading source, gives $A$ nothing, and counts $D$ among the guides.

**HITS**, for hyperlink-induced topic search, is due to Kleinberg (1999). It calls a good source an **authority** and a good guide a **hub**, and defines each by the other: a good hub links to many good authorities, and a good authority is linked from many good hubs. Kleinberg (1999, §3) motivates the pair by a failure of counting in-links. Within the query's graph, he found, ranking by in-degree typically worked much better than over all pages containing the query, and in some cases gave uniformly high-quality results, but for *java* the pages with the most in-links were two Java sites, pages advertising Caribbean vacations and the home page of Amazon Books. Authorities on one topic, he argues, should also be linked from the same pages, the hubs, and the hubs separate a topic's authorities from pages popular for any query. Unlike PageRank, HITS runs at query time, on a graph gathered for that query.

This page assumes [[pagerank|PageRank]], which defines eigenvectors, power iteration, teleportation and the five-page web, and, for SALSA, the stationary distributions of [[markov-chains|Markov Chains and Stationary Distributions]]. It is the home of HITS: the root set and base set, hubs and authorities, the convergence proof, topic drift, the tightly knit community effect and SALSA. It follows Kleinberg (1999, §§2, 3, 6 and 7), Manning, Raghavan and Schütze (2008, §21.3), Bharat and Henzinger (1998) and Lempel and Moran (2000). Every number the site computes on this page is computed by `tools/experiments/crawling/hits_math.py` in the site repository, which asserts them; numbers are rounded as printed.

## The graph HITS runs on: root set and base set

HITS does not score the whole web. It scores a few thousand pages chosen for one query, and the choice is half of the method. Kleinberg (1999, §2) builds the set in two steps.

1. **The root set.** Send the query to a text search engine and keep its top $t$ results. Kleinberg used AltaVista with $t = 200$.
2. **The base set.** Add every page that a root page links to, and the pages that link to a root page, at most $d$ of them for each root page. Kleinberg used $d = 50$ and reports that the base set's size is generally in the range 1,000 to 5,000 pages.

The second step answers two shortcomings of the root set. A strong authority often lacks the query's words: many pages on IBM's website are authoritative on computer hardware without containing the words *computer* or *hardware*, while a hub that collects hardware resources is likely to use them and to link to IBM (Manning, Raghavan and Schütze, 2008, §21.3.1). Following the root set's out-links brings such a page in, and following in-links to a root page that is an authority brings in the hubs that point to it. The root set alone also has too few links to analyze. Kleinberg (1999, §2) found 15 links between pages in different domains in the root set for *java*, and 28 for *censorship*, against $200 \times 199 = 39{,}800$ possible. The cap $d$ is needed because some pages are linked from several hundred thousand others.

One refinement removes links that carry little judgment. Kleinberg deletes **intrinsic** links, those between pages with the same domain name, and keeps **transverse** links, those between different domains, because links within a site very often exist only for navigation (Kleinberg, 1999, §2). He also suggests allowing at most $m$ pages from one domain, typically 4 to 8, to point to any one page, against mass endorsements such as a "site designed by" link on every page of a domain, but he did not use this in his experiments. What remains is a directed graph on the base set, and the rest of the method uses only that graph. From this point the query's words play no part: Manning, Raghavan and Schütze (2008, §21.3.1) note that once the root set is assembled, the query string is ignored. Kleinberg (1999, §7) states the aim of the construction: that the most relevant collection of hubs and authorities in the base set also be the most densely linked one, since that is the collection the computation finds. The sections below show what follows when it is not.

## Hubs and authorities reinforce each other: the two updates

Give every page $p$ of the graph an authority score $x_p$ and a hub score $y_p$, all starting at 1. Write $q \to p$ when page $q$ links to page $p$. HITS repeats two updates:

$$x_p \leftarrow \sum_{q \to p} y_q, \qquad y_p \leftarrow \sum_{p \to q} x_q.$$

The first sets a page's authority to the total hub score of the pages that link to it. The second sets a page's hub score to the total authority of the pages it links to. A popular page linked from many unrelated pages gains little from the first update when those pages are poor hubs, which is how Kleinberg intends the pair to separate the *java* authorities from the vacation advertisements. After each round the scores are rescaled, since only their proportions matter; without rescaling they would grow without bound. Kleinberg (1999, §3) scales each vector so that its squares sum to 1. This page scales each to sum to 1, which changes the numbers but not their proportions or the order of the pages. In Kleinberg's procedure the hub update uses the authority scores just computed in the same round, and so does this page.

**Example (one round on the five-page web).** After the first round from all ones, $C$ is the leading authority and $A$ and $B$ are the leading hubs. The five-page web has the links $A \to B$, $A \to C$, $B \to C$, $B \to E$, $C \to A$ and $D \to C$. With every hub score equal to 1, the authority update counts in-links:

$$(x_A, x_B, x_C, x_D, x_E) = (1,\ 1,\ 3,\ 0,\ 1).$$

The hub update then adds the new authority scores of each page's targets. $A$ links to $B$ and $C$, so $y_A = 1 + 3 = 4$. $B$ links to $C$ and $E$, so $y_B = 3 + 1 = 4$. $C$ links to $A$, so $y_C = 1$. $D$ links to $C$, so $y_D = 3$. $E$ links to nothing, so $y_E = 0$. Dividing each vector by its sum gives

$$x = (0.1667,\ 0.1667,\ 0.5,\ 0,\ 0.1667), \qquad y = (0.3333,\ 0.3333,\ 0.0833,\ 0.25,\ 0).$$

Page $D$ already shows the two roles apart. Nothing links to it, so its authority is zero, yet it is a fair hub because its one link goes to the best authority.

## The updates as power iteration on two symmetric matrices

Let $M$ be the **adjacency matrix** of the graph: $M_{qp} = 1$ if $q$ links to $p$, and 0 otherwise. Kleinberg (1999) and Manning, Raghavan and Schütze (2008, §21.3) call this matrix $A$; here $A$ already names a page. With the authority scores as a column vector $x$ and the hub scores as a column vector $y$, the two updates are

$$x \leftarrow M^{\mathsf{T}} y, \qquad y \leftarrow M x.$$

Entry $p$ of $M^{\mathsf{T}}y$ is $\sum_q M_{qp}\,y_q$, the sum of $y_q$ over the pages $q$ that link to $p$, and entry $p$ of $Mx$ is $\sum_q M_{pq}\,x_q$, the sum over the pages $p$ links to. Substituting one update into the other shows what a full round does to each vector alone:

$$x \leftarrow M^{\mathsf{T}} M\, x, \qquad y \leftarrow M M^{\mathsf{T}}\, y.$$

So, apart from rescaling, the authority vector is multiplied by the matrix $M^{\mathsf{T}}M$ once a round and the hub vector by $MM^{\mathsf{T}}$. This is power iteration, the method [[pagerank|PageRank]] uses, applied to two new matrices. For the five-page web, with rows and columns in the order $A$ to $E$,

$$M = \begin{pmatrix} 0 & 1 & 1 & 0 & 0 \\ 0 & 0 & 1 & 0 & 1 \\ 1 & 0 & 0 & 0 & 0 \\ 0 & 0 & 1 & 0 & 0 \\ 0 & 0 & 0 & 0 & 0 \end{pmatrix}, \quad M^{\mathsf{T}}M = \begin{pmatrix} 1 & 0 & 0 & 0 & 0 \\ 0 & 1 & 1 & 0 & 0 \\ 0 & 1 & 3 & 0 & 1 \\ 0 & 0 & 0 & 0 & 0 \\ 0 & 0 & 1 & 0 & 1 \end{pmatrix}, \quad MM^{\mathsf{T}} = \begin{pmatrix} 2 & 1 & 0 & 1 & 0 \\ 1 & 2 & 0 & 1 & 0 \\ 0 & 0 & 1 & 0 & 0 \\ 1 & 1 & 0 & 1 & 0 \\ 0 & 0 & 0 & 0 & 0 \end{pmatrix}.$$

The entries have a direct reading. Entry $(p, p')$ of $M^{\mathsf{T}}M$ is $\sum_q M_{qp} M_{qp'}$, the number of pages that link to both $p$ and $p'$. Its diagonal holds the in-degrees, $1, 1, 3, 0, 1$. The entry for $B$ and $C$ is 1 because one page, $A$, links to both. Entry $(q, q')$ of $MM^{\mathsf{T}}$ is the number of pages that both $q$ and $q'$ link to, and its diagonal holds the out-degrees, $2, 2, 1, 1, 0$. Both matrices are symmetric, which the link matrix of PageRank was not, and that makes the convergence proof below simpler than PageRank's.

## The iteration on the five-page web, round by round

The table runs the two updates on the five-page web from all ones, rescaling each vector to sum to 1 after every round. The last column is the distance $\sum_p \lvert x_p^{(k)} - x_p \rvert$ of the authority vector after round $k$ from its limit $x$.

| Round $k$ | Authority $A, B, C, D, E$ | Hub $A, B, C, D, E$ | Error |
|---|---|---|---|
| 1 | 0.1667, 0.1667, 0.5000, 0, 0.1667 | 0.3333, 0.3333, 0.0833, 0.2500, 0 | 0.33 |
| 2 | 0.0500, 0.2000, 0.5500, 0, 0.2000 | 0.3571, 0.3571, 0.0238, 0.2619, 0 | 0.10 |
| 3 | 0.0139, 0.2083, 0.5694, 0, 0.2083 | 0.3636, 0.3636, 0.0065, 0.2662, 0 | 0.028 |
| 4 | 0.0038, 0.2105, 0.5752, 0, 0.2105 | 0.3654, 0.3654, 0.0017, 0.2675, 0 | 0.0075 |
| 5 | 0.0010, 0.2111, 0.5768, 0, 0.2111 | 0.3659, 0.3659, 0.0005, 0.2678, 0 | 0.0020 |
| 6 | 0.0003, 0.2113, 0.5772, 0, 0.2113 | 0.3660, 0.3660, 0.0001, 0.2679, 0 | 0.00054 |
| 20 | 0.0000, 0.2113, 0.5774, 0, 0.2113 | 0.3660, 0.3660, 0.0000, 0.2679, 0 | $5 \times 10^{-12}$ |

The scores settle quickly, and two of them die. $A$'s authority and $C$'s hub score, which looked respectable after one round, shrink toward zero by a factor of nearly four each round. The limits are

$$x = (0,\ 0.2113,\ 0.5774,\ 0,\ 0.2113), \qquad y = (0.3660,\ 0.3660,\ 0,\ 0.2679,\ 0),$$

and numpy's eigenvector routine, applied to $M^{\mathsf{T}}M$ and $MM^{\mathsf{T}}$ and rescaled to sum to 1, returns the same two vectors. The proof in the next section shows why the iteration must land on eigenvectors, and the section on solving the five-page web exactly finds these limits in closed form.

## Why the iteration converges

Repeated multiplication by $M^{\mathsf{T}}M$ converges because the matrix is symmetric with eigenvalues that are not negative. A symmetric matrix stretches space by a different factor along each of its eigenvector directions. Applying it again and again makes the direction with the largest factor dominate, so the rescaled vector turns toward that direction. Three facts need checking: that the directions exist, that the start has some part along the dominant one, and that nothing else keeps pace.

**The formal version.** Let $B = M^{\mathsf{T}}M$, an $n \times n$ matrix. The argument for $MM^{\mathsf{T}}$ is the same with $M^{\mathsf{T}}$ in place of $M$ throughout, since $MM^{\mathsf{T}} = (M^{\mathsf{T}})^{\mathsf{T}}(M^{\mathsf{T}})$ has the same form.

**Step 1: an orthonormal basis of eigenvectors, with eigenvalues that are not negative.** $B$ is symmetric, since $(M^{\mathsf{T}}M)^{\mathsf{T}} = M^{\mathsf{T}}M$. By the spectral theorem for real symmetric matrices, there are orthonormal vectors $u_1, \dots, u_n$ with $B u_i = \lambda_i u_i$ and real eigenvalues, which we order as $\lambda_1 \ge \lambda_2 \ge \dots \ge \lambda_n$. None is negative: $\lambda_i = u_i^{\mathsf{T}} B u_i = (M u_i)^{\mathsf{T}}(M u_i) = \lVert M u_i \rVert^2 \ge 0$. If the graph has at least one link then $B$ is not the zero matrix and $\lambda_1 > 0$.

**Step 2: the expansion.** Let $m$ be the number of eigenvalues equal to the largest, so $\lambda_1 = \dots = \lambda_m > \lambda_{m+1}$. Write the starting vector in the basis, $z = \sum_i c_i u_i$ with $c_i = u_i^{\mathsf{T}} z$, and let

$$p = \sum_{i=1}^{m} c_i u_i$$

be the part of $z$ in the eigenspace of the largest eigenvalue. Each multiplication by $B$ multiplies the term along $u_i$ by $\lambda_i$, so

$$\frac{B^k z}{\lambda_1^k} = p + \sum_{i > m} c_i \left(\frac{\lambda_i}{\lambda_1}\right)^k u_i.$$

**Step 3: the remainder vanishes.** Every ratio in the sum satisfies $0 \le \lambda_i/\lambda_1 \le \lambda_{m+1}/\lambda_1 < 1$. Because the $u_i$ are orthonormal, the length of the sum is

$$\Big\lVert \sum_{i > m} c_i \left(\frac{\lambda_i}{\lambda_1}\right)^k u_i \Big\rVert = \sqrt{\sum_{i>m} c_i^2 \left(\frac{\lambda_i}{\lambda_1}\right)^{2k}} \le \left(\frac{\lambda_{m+1}}{\lambda_1}\right)^k \lVert z \rVert,$$

which tends to zero. So $B^k z / \lambda_1^k \to p$. If $p \ne 0$, rescaling removes the factor $\lambda_1^k$: the unit vector in the direction of $B^k z$ converges to $p / \lVert p \rVert$, and the vector rescaled to sum to 1 converges to $p$ divided by the sum of its entries, provided that sum is not zero. For the hub vector started at $\mathbf{1}$ it is positive: $p$ is the orthogonal projection of $\mathbf{1}$ onto the top eigenspace, so $\mathbf{1}^{\mathsf{T}}p = p^{\mathsf{T}}p = \lVert p \rVert^2 > 0$. For the authority vector, $(M^{\mathsf{T}}M)^k M^{\mathsf{T}}\mathbf{1} = M^{\mathsf{T}}(MM^{\mathsf{T}})^k\mathbf{1}$, so its limit direction is $M^{\mathsf{T}}$ applied to the hub limit, which has no negative entries when the largest eigenvalue is not repeated and so has a positive sum. Scaling by length, as Kleinberg does, needs no such condition. The limit satisfies $Bp = \lambda_1 p$, so it is an eigenvector for the largest eigenvalue. The bound on the remainder shrinks by the factor $\lambda_{m+1}/\lambda_1$ each round.

**Step 4: the start has a part along the top eigenspace.** It remains to show $p \ne 0$ for the starting vectors HITS uses. First, the top eigenspace contains a vector with no negative entries. Take a unit eigenvector $u$ for $\lambda_1$ and let $\lvert u \rvert$ be the vector of the absolute values of its entries, also of unit length. Since the entries of $B$ are not negative,

$$\lvert u \rvert^{\mathsf{T}} B\, \lvert u \rvert = \sum_{i,j} B_{ij}\, \lvert u_i \rvert\, \lvert u_j \rvert \ \ge\ \sum_{i,j} B_{ij}\, u_i u_j = u^{\mathsf{T}} B u = \lambda_1.$$

On the other hand, for any unit vector $w = \sum_i a_i u_i$, $w^{\mathsf{T}} B w = \sum_i \lambda_i a_i^2 \le \lambda_1 \sum_i a_i^2 = \lambda_1$, with equality only if $a_i = 0$ whenever $\lambda_i < \lambda_1$, that is, only if $w$ lies in the top eigenspace. So $\lvert u \rvert^{\mathsf{T}} B \lvert u \rvert = \lambda_1$ exactly and $\lvert u \rvert$ is itself an eigenvector for $\lambda_1$.

Now take the start. If $z = \mathbf{1}$, the vector of all ones, then $z^{\mathsf{T}} \lvert u \rvert = \sum_i \lvert u_i \rvert > 0$, so $z$ is not orthogonal to the top eigenspace and $p \ne 0$. This covers the hub vector, which starts at $\mathbf{1}$ and is multiplied by $MM^{\mathsf{T}}$. The authority vector after the first half round is $M^{\mathsf{T}}\mathbf{1}$, the vector of in-degrees, and from there it is multiplied by $B = M^{\mathsf{T}}M$. Its inner product with $\lvert u \rvert$ is $\mathbf{1}^{\mathsf{T}} M \lvert u \rvert$, the sum of the entries of $M\lvert u \rvert$. Those entries are not negative, and they are not all zero, because $M^{\mathsf{T}}(M \lvert u \rvert) = \lambda_1 \lvert u \rvert \ne 0$. So the sum is positive and again $p \ne 0$. $\blacksquare$

The proof gives two theorems:

- **Convergence.** Started from all ones, the rescaled authority and hub vectors converge.
- **The limits.** If the largest eigenvalue is not repeated ($m = 1$), the limits are the **principal eigenvectors** of $M^{\mathsf{T}}M$ and $MM^{\mathsf{T}}$: the unique eigenvectors for $\lambda_1$ with nonnegative entries and the chosen scale. They depend only on the graph.

Kleinberg (1999, §3) states both, as Theorems 3.1 and 3.2. He cites the power-iteration step as a standard result of linear algebra and makes the technical assumption $\lvert \lambda_1 \rvert > \lvert \lambda_2 \rvert$, remarking that without it the analysis "becomes less clean, but it is not affected in any substantial way". The proof above needs the assumption only for the second theorem. Without it the iteration still converges, but its limit depends on the starting vector, as the section on a repeated largest eigenvalue shows.

The proof also gives the two conditions in the form a user needs. The starting vector must not be orthogonal to the top eigenspace, which holds for any start with all entries positive, by the same inner product with $\lvert u \rvert$. And the speed is set by the **eigenvalue gap**, the ratio $\lambda_{m+1}/\lambda_1$ of the next distinct eigenvalue to the largest: the smaller the ratio, the faster the convergence.

**The check on the five-page web.** The eigenvalues of both matrices are $3.7321,\ 1,\ 1,\ 0.2679,\ 0$. The largest is not repeated, and the ratio is $1/3.7321 = 0.268$. In the table of rounds, the ratios of successive errors are $0.300$, $0.278$, $0.271$, $0.269$ and then $0.268$. Thirty random starting vectors with positive entries, drawn with a fixed seed, all reach the same limits. A start that is orthogonal to the principal hub vector does not: beginning with hub weight on $C$ alone, the iteration stays at authority $(1, 0, 0, 0, 0)$ and hub $(0, 0, 1, 0, 0)$ forever, an eigenvector for the eigenvalue 1.

In practice the iteration is stopped early. Kleinberg (1999, §3) found that 20 rounds were essentially always enough for the 5 to 10 largest scores in each vector to become stable. Manning, Raghavan and Schütze (2008, §21.3.1) write that experiments have suggested that about five iterations give fairly good results, since only the relative order of the top pages is needed. How many rounds suffice depends on the eigenvalue gap and on the order of the updates; the section on tightly knit communities gives a graph where five rounds of the updates in this page's order name a different leader from the converged method.

## When the largest eigenvalue is repeated, the start decides the scores

When the largest eigenvalue of $M^{\mathsf{T}}M$ is repeated ($m > 1$), Step 3 of the convergence proof still applies: the iteration converges, but to $p$, the part of the starting vector in the top eigenspace, and that depends on the start. There is then no single principal eigenvector, and the scores are not a property of the graph alone.

**Example (two separate links).** A web with only the links $X \to Y$ and $Z \to W$ has no principal eigenvector, and HITS returns whatever proportions it was started with. Here $M^{\mathsf{T}}M$ has a 1 in the diagonal places of $Y$ and $W$ and zeros elsewhere, so its eigenvalues are $1, 1, 0, 0$ and every vector supported on $Y$ and $W$ is an eigenvector for the largest. Starting from all ones gives authorities $(Y, W) = (0.5, 0.5)$. Starting with hub scores $(X, Y, Z, W) = (3, 1, 1, 1)$ gives $(0.75, 0.25)$. Starting with $(1, 0, 9, 0)$ gives $(0.1, 0.9)$. Each is reached in one round and never changes.

The example is extreme, but its cause is ordinary. When the graph falls into pieces with no links between them, $M^{\mathsf{T}}M$ splits into separate blocks, one for each piece, and its eigenvalues are those of the blocks. If two blocks tie for the largest eigenvalue, the scores divide between them according to the start. If one block has the largest eigenvalue alone, the proof shows that every page outside it converges to zero, however many links it has. That is the fate of $A$ on the five-page web, and the tightly knit community effect is the same fact at a larger scale. PageRank avoids both problems by teleporting, which makes every entry of its matrix positive and its principal eigenvector unique ([[pagerank|PageRank]] proves this). HITS has no such step.

Kleinberg (1999, §6) puts the other eigenvectors to use. The non-principal eigenvectors of $M^{\mathsf{T}}M$ and $MM^{\mathsf{T}}$, which have both positive and negative entries, pick out further densely linked groups of hubs and authorities at their positive and negative ends. For the query *jaguar\**, the principal eigenvector's authorities were pages about the Atari Jaguar product, and the second and third non-principal eigenvectors held the Jacksonville Jaguars football team and the car maker.

## HITS as the singular value decomposition of the link matrix

The two eigenvector problems of HITS, one for $M^{\mathsf{T}}M$ and one for $MM^{\mathsf{T}}$, are one problem. Every real matrix has a **singular value decomposition**

$$M = U \Sigma V^{\mathsf{T}},$$

where the columns $u_1, u_2, \dots$ of $U$ are orthonormal, the columns $v_1, v_2, \dots$ of $V$ are orthonormal, and $\Sigma$ is diagonal with entries $\sigma_1 \ge \sigma_2 \ge \dots \ge 0$, the **singular values**. Multiplying out, and using $U^{\mathsf{T}}U = I$ and $V^{\mathsf{T}}V = I$,

$$M^{\mathsf{T}}M = V \Sigma U^{\mathsf{T}} U \Sigma V^{\mathsf{T}} = V \Sigma^2 V^{\mathsf{T}}, \qquad MM^{\mathsf{T}} = U \Sigma V^{\mathsf{T}} V \Sigma U^{\mathsf{T}} = U \Sigma^2 U^{\mathsf{T}}.$$

So the eigenvectors of $M^{\mathsf{T}}M$ are the right singular vectors $v_i$, the eigenvectors of $MM^{\mathsf{T}}$ are the left singular vectors $u_i$, and both matrices have the eigenvalues $\sigma_i^2$. In these terms, when the largest singular value is not repeated:

- the authority vector is the first right singular vector $v_1$ of the adjacency matrix;
- the hub vector is the first left singular vector $u_1$;
- the two are tied by $M v_1 = \sigma_1 u_1$ and $M^{\mathsf{T}} u_1 = \sigma_1 v_1$, which are the two HITS updates at their fixed point, with $\sigma_1$ as the rescaling factor.

For the five-page web, numpy's decomposition gives singular values $1.9319,\ 1,\ 1,\ 0.5176,\ 0$, whose squares are the eigenvalues of $M^{\mathsf{T}}M$, and its first singular vectors are the hub and authority vectors of the table of rounds. The largest is $\sigma_1 = \sqrt{2 + \sqrt{3}}$.

A classical fact about the decomposition says what HITS is fitting: $\sigma_1 u_1 v_1^{\mathsf{T}}$ is the best approximation of $M$ by a matrix of rank one, in the sense of least squared error (the Eckart–Young theorem, which Manning, Raghavan and Schütze, 2008, §18.3, state for low-rank approximation). Read this way, which is the site's reading rather than Kleinberg's, HITS summarizes the link matrix by a single pattern, "page $q$ links to page $p$ in proportion to $q$'s hub score times $p$'s authority score", and reports that pattern. [[latent-semantic-indexing|Latent semantic indexing]] applies the same decomposition to the matrix of terms and documents and keeps more than one pattern. [[svd-in-statistics|The Singular Value Decomposition in Statistics]] proves that every real matrix has the decomposition and proves the best low-rank approximation that this rank-one reading relies on.

## The five-page web solved exactly

The HITS limits on the five-page web can be found by hand, which shows where the zeros come from. In $M^{\mathsf{T}}M$, the row and column of $D$ are zero, because $D$ has no in-links. The row and column of $A$ hold only the diagonal 1: $A$'s one in-link comes from $C$, and $C$ links to nothing else, so no page links to $A$ and to another page. The matrix therefore splits into three blocks, $\{A\}$ with eigenvalue 1, $\{D\}$ with eigenvalue 0, and $\{B, C, E\}$:

$$\begin{pmatrix} 1 & 1 & 0 \\ 1 & 3 & 1 \\ 0 & 1 & 1 \end{pmatrix}.$$

$B$ and $E$ enter this block in the same way, so look for an eigenvector of the form $(1, c, 1)$. The first row gives $1 + c = \lambda$, and the second gives $2 + 3c = \lambda c$. Substituting $\lambda = 1 + c$ into the second, $2 + 3c = c + c^2$, so $c^2 - 2c - 2 = 0$ and $c = 1 \pm \sqrt{3}$. The positive root gives the eigenvalue $\lambda_1 = 2 + \sqrt{3} \approx 3.732$ with eigenvector $(1,\ 1 + \sqrt{3},\ 1)$. The other root gives $2 - \sqrt{3} \approx 0.268$, and the vector $(1, 0, -1)$ gives the block's third eigenvalue, 1.

The largest eigenvalue of the whole matrix is therefore $2 + \sqrt{3}$, from the block $\{B, C, E\}$, and the principal eigenvector is zero outside that block. Dividing $(1,\ 1 + \sqrt{3},\ 1)$ by its sum $3 + \sqrt{3}$ gives the authority scores

$$x_B = x_E = \frac{1}{3 + \sqrt{3}} = \frac{3 - \sqrt{3}}{6} \approx 0.2113, \qquad x_C = \frac{1 + \sqrt{3}}{3 + \sqrt{3}} = \frac{1}{\sqrt{3}} \approx 0.5774, \qquad x_A = x_D = 0.$$

The hub scores follow from one more update, $y \propto Mx$. With $x \propto (0,\ 1,\ 1 + \sqrt{3},\ 0,\ 1)$: $y_A = x_B + x_C = 2 + \sqrt{3}$, $y_B = x_C + x_E = 2 + \sqrt{3}$, $y_C = x_A = 0$, $y_D = x_C = 1 + \sqrt{3}$ and $y_E = 0$. Dividing by the sum $5 + 3\sqrt{3}$,

$$y_A = y_B = \frac{2 + \sqrt{3}}{5 + 3\sqrt{3}} = \frac{\sqrt{3} - 1}{2} \approx 0.3660, \qquad y_D = \frac{1 + \sqrt{3}}{5 + 3\sqrt{3}} = 2 - \sqrt{3} \approx 0.2679, \qquad y_C = y_E = 0.$$

These are the limits the iteration reached. $C$ is the authority, with the hubs $A$, $B$ and $D$ pointing to it. $A$ ends with no authority although it started with one in-link, like $B$ and $E$: its in-link comes from a page that is a hub for nothing else, so it sits in a block of its own whose eigenvalue, 1, loses to $2 + \sqrt{3}$, and the reinforcement between hubs and authorities never reaches it.

## HITS and PageRank compared on the five-page web

PageRank and HITS read the same links and can disagree completely, as they do about $A$. The table gives PageRank with damping factor $d = 0.85$, as [[pagerank|PageRank]] computes it, beside the HITS limits.

| Page | PageRank ($d = 0.85$) | HITS authority | HITS hub |
|---|---|---|---|
| A | 0.3171 | 0 | 0.3660 |
| B | 0.1872 | 0.2113 | 0.3660 |
| C | 0.3113 | 0.5774 | 0 |
| D | 0.0524 | 0 | 0.2679 |
| E | 0.1320 | 0.2113 | 0 |

The disagreements on the five-page web trace to three differences in design.

**One score against two.** PageRank passes importance forward along links: a page is important if important pages link to it. HITS passes weight forward and backward in turn. A page with no in-links has no PageRank beyond its share of teleportation, but it can be a strong hub, as $D$ is.

**Teleportation against none.** PageRank's teleportation gives every page a share and every pair of pages a path, so $A$ keeps the rank that $C$ passes it. HITS keeps only the block of $M^{\mathsf{T}}M$ with the largest eigenvalue, so $A$, alone in a block with eigenvalue 1, ends at zero.

**Query-independent against query-dependent.** PageRank is computed once for the whole collection, before any query; Manning, Raghavan and Schütze (2008, §21.2.2) call it "a query-independent measure of the static quality of each web page". HITS is computed for each query on that query's base set. Its scores are specific to the topic, and the price is an eigenvector computation at query time, on a graph that must first be assembled from the root set's in-links and out-links, the queries a [[distributed-crawling|connectivity server]] answers.

**Stability and manipulation.** Manning, Raghavan and Schütze (2008, §21.4) write that Ng and colleagues suggest that PageRank's scores are less sensitive than HITS's to small changes in the graph, and add that the teleport operation has been noted to contribute much of that robustness. They also note that both methods can be manipulated by inserting links, as link farms do.

## Topic drift: a denser, broader topic wins the base set

Once the base set is built, HITS ignores the query, so nothing but the base set holds the result to the topic. Kleinberg (1999, §7) observed that for a query that is too narrow, the base set often does not contain a dense enough group of relevant pages, and the authorities of a broader, competing topic win instead. He called this **diffusion**. His example is *WWW conferences*: AltaVista then indexed roughly 300 pages containing the phrase, and the main authorities of the base set were very general resources about the web. The conference pages were there, but in a weaker pattern: among the first 20 non-principal eigenvectors, the one whose pages contained the phrase most often was the 11th, whose authorities, at its negative end, were pages of the World Wide Web conferences of 1994 and 1995.

Bharat and Henzinger (1998, §2.3) call the same failure the **topic drift** problem: well-connected pages that are not about the query take the top places. On *jaguar and car*, the computation drifted to the general topic of cars and returned the home pages of car manufacturers as authorities and lists of manufacturers as hubs. They name two other failures they found with a visualization tool: many pages on one host linking to a single page on another, which gives one author's opinion undue weight, and links inserted automatically by authoring tools. Against the first, they give each of $k$ links from one host to a single page the weight $1/k$ (§3). Against drift, they measure each page's similarity to a broader query made from the first 1,000 words of every root-set page, and either remove pages below a threshold or weight each page's influence by its similarity (§4). In their user evaluation on 28 topics, the best combination raised precision at 10 documents over Kleinberg's algorithm by at least 45% (§1). The price was time: content analysis of the whole base set meant downloading roughly 2,000 pages, about 30 minutes against about half a minute for the link computation, which led them to analyze only selected pages (§6).

Manning, Raghavan and Schütze (2008, §21.3.1) describe a related effect. For the English query *japan elementary schools*, many of the top hubs and authorities had titles in non-Latin characters, very likely pages in Japanese, and some were in other languages. They take these pages to have entered the base set through links, since the query string plays no part after the root set is built.

## The tightly knit community effect

The principal eigenvector favors the most densely linked group of hubs and authorities, which need not be the largest or the most relevant. Lempel and Moran (2000, §5.1) define a **tightly knit community** as a small but highly interconnected set of pages, and the **TKC effect** as such a community scoring high in link analysis although its pages are not authoritative on the topic, or cover only one aspect of it. On the web they report examples, from collections assembled in February 1999 (§5.2). For *java*, all ten of HITS's top authorities belonged to the EarthWeb network of sites, linked to one another across different domain names so that Kleinberg's filter of intrinsic links kept the links. For *abortion*, all ten were pro-life resources, where their own method, SALSA, returned six pro-choice and four pro-life sites.

**Example (a small dense community beats a larger one).** In a 16-page graph built here to show the effect (Lempel and Moran, 2000, §5.1, refer to a construction of their own in the full version of their paper), HITS gives all of the authority to the three pages of the small community and none to the most linked page of the graph. Community 1 has three hubs that each link to all three of its authorities $a_1, a_2, a_3$: 9 links, in-degree 3 each. Community 2 has six hubs that all link to authority $b_1$, and in pairs to $b_2$, $b_3$ and $b_4$: 12 links, with in-degree 6 for $b_1$ and 2 for the others. No link joins the communities, so $M^{\mathsf{T}}M$ has one block for each. The block of community 1 is the $3 \times 3$ matrix of all 3s, with largest eigenvalue 9. The block of community 2 has 6 on the diagonal for $b_1$, 2 on the rest of the diagonal and 2 between $b_1$ and each other page. Trying an eigenvector $(s, t, t, t)$ gives $6s + 6t = \lambda s$ and $2s + 2t = \lambda t$, so $\lambda = 8$ with $(3, 1, 1, 1)$. Since $9 > 8$, the limit is

| Page | In-degree | HITS authority | SALSA authority |
|---|---|---|---|
| $a_1, a_2, a_3$ | 3 each | 0.3333 each | 0.1429 each |
| $b_1$ | 6 | 0 | 0.2857 |
| $b_2, b_3, b_4$ | 2 each | 0 | 0.0952 each |

The community with more pages, more links and the single most linked page ends with no authority, because the smaller one is completely interlinked and so has the larger eigenvalue. The eigenvalue ratio here is $8/9$, so the effect takes time to appear. After 5 rounds $b_1$ still leads, with $0.227$ against $0.182$ for each $a_i$. Each round multiplies community 2's share, relative to community 1's, by $8/9$. After 20 rounds community 2 holds $0.125$ of the authority, and after 50 rounds $0.004$. With the authority update first, as on this page and in Kleinberg's procedure, $b_1$ still leads after six rounds, and the $a_i$ lead from round 7 on, the converged order. With the hub update first, as in Manning, Raghavan and Schütze's Equation 21.8, the $a_i$ lead from round 4, and after five rounds they have $0.214$ against $0.178$ for $b_1$. So on this graph the number of rounds an early stop needs depends on the order of the updates as well as on the eigenvalue ratio.

## SALSA: hubs and authorities from two random walks

Lempel and Moran (2000) proposed SALSA, the stochastic approach for link-structure analysis, to keep the two roles of HITS while making the coupling between hubs and authorities "less tight" (§1); that this coupling is what the TKC effect exploits is the site's reading, which their finding that SALSA is less vulnerable to the effect (§5.2) supports without isolating. SALSA replaces the mutual reinforcement with two random walks on the same base set (§4). The authority walk steps from an authority back along one of its in-links, chosen at random, to a hub, and then forward along one of that hub's out-links, chosen at random, to an authority. The hub walk does the reverse. Authorities are ranked by the long-run distribution of the first walk and hubs by that of the second.

In matrix terms, HITS iterates $M^{\mathsf{T}}M$. SALSA's authority walk has the transition matrix $M_c^{\mathsf{T}} M_r$, restricted to the pages with at least one in-link, where $M_r$ is $M$ with each row divided by its out-degree and $M_c$ is $M$ with each column divided by its in-degree. Every row of this product sums to 1, so it is the transition matrix of a Markov chain, and the stationary distributions and reversibility used below are defined in [[markov-chains|Markov Chains and Stationary Distributions]]. Lempel and Moran prove that within a connected piece of the graph the long-run probability of an authority is proportional to its in-degree, and that a walk started from the uniform distribution leaves each piece the share of probability it began with (2000, §6.1, Propositions 1 and 2). Their proof checks directly that the in-degree vector is stationary. A shorter way to see it, the site's: with probability proportional to in-degree $d_i$, the flow from authority $i$ to authority $j$ is $d_i \cdot \frac{1}{d_i}\sum_h \frac{1}{\text{out}(h)}$, summed over the hubs $h$ that link to both, and this is the same in both directions, so the chain is reversible and in-degrees are stationary.

SALSA is thus a weighted count of in-links, which Lempel and Moran note needs no iterative eigenvector computation at all (§6.1). In the 16-page graph it ranks $b_1$ first: community 2 holds 4 of the 7 authorities, so it keeps $\frac{4}{7}$ of the probability, and $b_1$ has 6 of its 12 links, giving $\frac{4}{7} \times \frac{6}{12} = 0.2857$. On the five-page web, $A$'s in-link comes from a hub that links nowhere else, so $A$ is a piece of its own and keeps its starting share of one quarter of the four authorities. SALSA gives $A$, $B$, $C$ and $E$ the scores $0.25$, $0.15$, $0.45$ and $0.15$, so $A$ keeps a quarter where HITS gave it zero.

On the queries they report, Lempel and Moran find SALSA less vulnerable to the TKC effect (§5.2), and they raise a tension with Kleinberg's starting point (§6.2). Kleinberg had shown examples where ranking by in-degree failed, yet SALSA's rankings, which on their unweighted collections are equivalent to in-degree normalized by the size of each connected piece, "seem quite satisfactory" there. Their reading is that in-degree does well inside many carefully assembled base sets, at the task of finding the top ten pages, and they make no claim for the rest of the ranking.

## Terms used on this page

- **Authority:** a page linked from many good hubs; its score is the sum of the hub scores of the pages linking to it.
- **Hub:** a page that links to many good authorities; its score is the sum of the authority scores of the pages it links to.
- **Root set:** the top $t$ results of a text search for the query ($t = 200$ in Kleinberg's experiments).
- **Base set:** the root set with the pages it links to and up to $d$ pages linking to each root page ($d = 50$ in Kleinberg's experiments).
- **Intrinsic and transverse links:** links between pages with the same domain name, which HITS deletes, and between different domains, which it keeps.
- **Principal eigenvector:** the eigenvector for the largest eigenvalue, with nonnegative entries, unique up to scale when that eigenvalue is not repeated.
- **Eigenvalue gap:** here, the ratio $\lambda_{m+1}/\lambda_1$ of the next distinct eigenvalue to the largest, which sets the speed of convergence.
- **Singular value decomposition:** $M = U\Sigma V^{\mathsf{T}}$; the HITS authority and hub vectors are its first right and left singular vectors.
- **Diffusion, topic drift:** Kleinberg's and Bharat and Henzinger's names for the top hubs and authorities leaving the query's topic for a broader or neighboring one.
- **Tightly knit community (TKC) effect:** a small, highly interconnected set of pages scoring high although it is not authoritative on the topic, or covers one aspect of it.
- **SALSA:** Lempel and Moran's method, which ranks authorities and hubs by the stationary distributions of two random walks that alternate a backward and a forward link.

## Worked problems

Problems 1 to 4 are adapted from Manning, Raghavan and Schütze (2008), Exercises 21.19 to 21.22, restated in our own words; Problem 4 uses a new graph and a new teleport probability. Problem 5 is posed here. The numbers the site computes in the solutions are computed and asserted by `hits_math.py`.

**Problem 1 (a page's scores after one round, adapted from Exercise 21.19).** If all hub and authority scores start at 1, what are a page's scores after one round?

Its authority score is its in-degree, and its hub score depends on the order of the two updates. The authority update gives $x_p = \sum_{q \to p} 1$, the number of pages linking to $p$. If the hub update is applied at the same time, using the old authority scores of 1, then $y_p = \sum_{p \to q} 1$ is the out-degree of $p$. If it is applied after the authority update, as in Kleinberg's procedure and on this page, then $y_p = \sum_{p \to q} x_q$ is the sum of the in-degrees of the pages $p$ links to. On the five-page web the in-degrees are $(1, 1, 3, 0, 1)$ and the out-degrees $(2, 2, 1, 1, 0)$, while the sequential hub scores are $(4, 4, 1, 3, 0)$, as in the one-round example.

Manning, Raghavan and Schütze (2008, §21.3, Equation 21.8) run the updates in the other order: hub scores first, then authority scores from the new hub scores. Then $y_p$ is the out-degree of $p$, and $x_p = \sum_{q \to p} y_q$ is the sum of the out-degrees of the pages that link to $p$. On the five-page web that gives hub scores $(2, 2, 1, 1, 0)$ and authority scores $(1, 2, 5, 0, 2)$: $A$ is linked from $C$, with out-degree 1; $B$ from $A$, with 2; $C$ from $A$, $B$ and $D$, with $2 + 2 + 1 = 5$; and $E$ from $B$, with 2.

Counting links is thus the first approximation that HITS refines, in every order. When the largest eigenvalue is not repeated, all three orders converge to the same limits: each sequential order multiplies the hub vector by $MM^{\mathsf{T}}$ once a round, and the simultaneous order does so once every two rounds.

**Problem 2 (what the entries of the two matrices count, adapted from Exercise 21.20).** How should the entries of $MM^{\mathsf{T}}$ and $M^{\mathsf{T}}M$ be interpreted, and how do they relate to the term co-occurrence matrix of latent semantic indexing?

Entry $(q, q')$ of $MM^{\mathsf{T}}$ is $\sum_p M_{qp}M_{q'p}$. Each term is 1 exactly when both $q$ and $q'$ link to $p$, so the entry counts the pages that $q$ and $q'$ both link to. Two pages with a large entry cite many of the same pages. The diagonal entry $(q, q)$ is the out-degree of $q$. Entry $(p, p')$ of $M^{\mathsf{T}}M$ is $\sum_q M_{qp}M_{qp'}$, the number of pages that link to both $p$ and $p'$: how often the two are cited together. Its diagonal entry is the in-degree of $p$.

The co-occurrence matrix is $CC^{\mathsf{T}}$, where $C$ is the term-document matrix (Manning, Raghavan and Schütze, 2008, §18.2). The construction is the same with terms in the role of linked pages and documents in the role of linking pages: for a 0/1 matrix, entry $(t, t')$ of $CC^{\mathsf{T}}$ counts the documents in which terms $t$ and $t'$ both occur. $M^{\mathsf{T}}M$ measures the co-occurrence of two pages in the link lists of other pages, as $CC^{\mathsf{T}}$ measures the co-occurrence of two terms in documents.

**Problem 3 (the principal eigenvalues, adapted from Exercise 21.21).** What are the principal eigenvalues of $MM^{\mathsf{T}}$ and $M^{\mathsf{T}}M$?

They are equal, and each is $\sigma_1^2$, the square of the largest singular value of $M$, as the singular value decomposition shows. A direct proof shows more, that the two matrices share all their nonzero eigenvalues. Suppose $M^{\mathsf{T}}M x = \lambda x$ with $\lambda \ne 0$ and $x \ne 0$. Multiply on the left by $M$: $MM^{\mathsf{T}}(Mx) = \lambda (Mx)$. The vector $Mx$ is not zero, since $M^{\mathsf{T}}(Mx) = \lambda x \ne 0$. So $Mx$ is an eigenvector of $MM^{\mathsf{T}}$ with the same eigenvalue $\lambda$. The same argument with $M$ and $M^{\mathsf{T}}$ exchanged, starting from $MM^{\mathsf{T}}y = \lambda y$, shows that $M^{\mathsf{T}}y$ is an eigenvector of $M^{\mathsf{T}}M$ for $\lambda$. Every nonzero eigenvalue of one matrix is therefore an eigenvalue of the other, and in particular the largest is shared. It also shows how the two principal eigenvectors are related: the hub vector is $M$ times the authority vector, rescaled. Kleinberg (1999, §6, Proposition 6.1) states that the two matrices have the same multiset of eigenvalues, with eigenvectors that can be chosen related in this way.

On the five-page web the shared principal eigenvalue is $2 + \sqrt{3} \approx 3.732$. The script confirms that the two matrices have the same eigenvalues, the largest being $\sigma_1^2$, on 200 random 6-by-6 link matrices.

**Problem 4 (PageRank, hubs and authorities on four pages, adapted from Exercise 21.22).** Four pages have the links $d_4 \to d_1$, $d_1 \to d_2$, $d_1 \to d_3$, $d_2 \to d_3$ and $d_3 \to d_2$. Compute PageRank with teleport probability $0.2$, teleporting uniformly, and the hub and authority scores normalized so that the largest of each is 1. Give the order of the four pages under each score, with ties.

*PageRank.* In the notation of [[pagerank|PageRank]], teleport probability $0.2$ is damping factor $d = 0.8$, and no page is dangling. Nothing links to $d_4$, so it receives only teleportation: $\pi_4 = 0.2/4 = 0.05$. Page $d_1$ receives teleportation and all of $d_4$'s rank: $\pi_1 = 0.05 + 0.8 \times 0.05 = 0.09$. Pages $d_2$ and $d_3$ are symmetric: exchanging them maps the graph to itself, and the steady state is unique, so $\pi_2 = \pi_3$. The four values sum to 1, so $\pi_2 = \pi_3 = (1 - 0.05 - 0.09)/2 = 0.43$. As a check, $d_2$ receives half of $d_1$'s rank and all of $d_3$'s: $0.05 + 0.8\,(0.09/2 + 0.43) = 0.05 + 0.8 \times 0.475 = 0.43$. The order is $d_2 = d_3 > d_1 > d_4$.

*Authorities.* With rows and columns in the order $d_1, d_2, d_3, d_4$,

$$M = \begin{pmatrix} 0 & 1 & 1 & 0 \\ 0 & 0 & 1 & 0 \\ 0 & 1 & 0 & 0 \\ 1 & 0 & 0 & 0 \end{pmatrix}, \qquad M^{\mathsf{T}}M = \begin{pmatrix} 1 & 0 & 0 & 0 \\ 0 & 2 & 1 & 0 \\ 0 & 1 & 2 & 0 \\ 0 & 0 & 0 & 0 \end{pmatrix}, \qquad MM^{\mathsf{T}} = \begin{pmatrix} 2 & 1 & 1 & 0 \\ 1 & 1 & 0 & 0 \\ 1 & 0 & 1 & 0 \\ 0 & 0 & 0 & 1 \end{pmatrix}.$$

$M^{\mathsf{T}}M$ splits into blocks. Page $d_1$ is alone, with eigenvalue 1, because its only in-link comes from $d_4$, which links to nothing else. Page $d_4$, with no in-links, has eigenvalue 0. On $\{d_2, d_3\}$ the block has eigenvectors $(1, 1)$ with eigenvalue $2 + 1 = 3$ and $(1, -1)$ with eigenvalue $2 - 1 = 1$. The largest eigenvalue, 3, is not repeated, and its eigenvector is $(0, 1, 1, 0)$. That vector already has largest entry 1, so the authority scores are $(0, 1, 1, 0)$. The order is $d_2 = d_3 > d_1 = d_4$.

*Hubs.* The hub vector is $M$ times the authority vector: $y \propto Mx = (1 + 1,\ 1,\ 1,\ 0) = (2, 1, 1, 0)$. It is an eigenvector of $MM^{\mathsf{T}}$ for the eigenvalue 3, as the first row confirms: $2 \cdot 2 + 1 + 1 = 6 = 3 \cdot 2$. Divided by its largest entry, the hub scores are $(1, 0.5, 0.5, 0)$. The order is $d_1 > d_2 = d_3 > d_4$.

Page $d_1$ is the case of $A$ on the five-page web in small. After the first round from all ones, scaled so the largest is 1, its authority is 0.5 and $d_4$'s hub score is 0.25. Each later round multiplies both by $1/3$, the ratio of $d_1$'s eigenvalue to the largest: $d_1$'s authority is $0.1667$, $0.0556$ and $0.0185$ after rounds 2 to 4. In the scaling to a sum of 1, the limits are authority $(0, 0.5, 0.5, 0)$ and hub $(0.5, 0.25, 0.25, 0)$; the scaling changes the numbers and not the order. $d_1$ is the best hub, has no authority although a page links to it, and ranks third under PageRank, which passes it all of $d_4$'s rank.

**Problem 5 (a three-link graph by hand).** A graph has pages $P, Q, R, S$ and links $P \to R$, $Q \to R$ and $Q \to S$. Find the hub and authority scores, scaled to sum to 1, and the rate at which the iteration approaches them.

Only $R$ and $S$ have in-links, so only they can have authority. $R$ is linked from $P$ and $Q$, $S$ from $Q$, and one page, $Q$, links to both. On $\{R, S\}$,

$$M^{\mathsf{T}}M = \begin{pmatrix} 2 & 1 \\ 1 & 1 \end{pmatrix}, \qquad \det\begin{pmatrix} 2 - \lambda & 1 \\ 1 & 1 - \lambda \end{pmatrix} = \lambda^2 - 3\lambda + 1 = 0, \qquad \lambda = \frac{3 \pm \sqrt{5}}{2}.$$

The largest eigenvalue is $\lambda_1 = (3 + \sqrt{5})/2 \approx 2.618$. Its eigenvector $(x_R, x_S)$ satisfies the second row, $x_R + x_S = \lambda_1 x_S$, so $x_R = (\lambda_1 - 1)\,x_S = 1.618\,x_S$. Scaled to sum to 1,

$$x_R = \frac{1.618}{2.618} = 0.618, \qquad x_S = \frac{1}{2.618} = 0.382, \qquad x_P = x_Q = 0.$$

The hubs follow from $y \propto Mx$: $y_P = x_R = 0.618$ and $y_Q = x_R + x_S = 1$, before scaling. Dividing by $1.618$ gives $y_P = 0.382$ and $y_Q = 0.618$, with $y_R = y_S = 0$. The number $1.618$ is the golden ratio $\varphi = (1 + \sqrt{5})/2$, and $\lambda_1 = \varphi^2$.

$R$ is the better authority, as its two in-links suggest, and $Q$ is the better hub, since it points to both authorities. The other eigenvalue is $(3 - \sqrt{5})/2 \approx 0.382$, so the error shrinks by the factor $0.382/2.618 = 0.146$ each round. The iteration from all ones gives $x_R = 0.6667$, $0.6250$, $0.6190$ and $0.6182$ in its first four rounds.

## HITS finds the most densely linked community, not the topic

HITS returns the principal eigenvectors of $M^{\mathsf{T}}M$ and $MM^{\mathsf{T}}$, which pick out what Kleinberg describes as, in a sense, the most densely linked collection of hubs and authorities in the base set. Where the graph falls into pieces, every page outside the piece with the largest eigenvalue converges to zero, at the rate the eigenvalue gap sets, however many links it has. Whether that collection is the query's topic depends on the base set, as Kleinberg intended. On the five-page web it makes $C$ the authority and leaves $A$, alone in a weaker block, with nothing. On *WWW conferences* and *jaguar and car* a broader topic was better linked than the query's; on the 16-page graph a fully interlinked community of 3 authorities beat one of 4 with the most linked page; and where two parts tie, the starting vector divides the scores. Bharat and Henzinger and SALSA keep the two roles and change what counts: the first weight links by host and pages by their text, the second weighs each connected piece by its number of authorities. PageRank, with one score, avoids the zeros by teleportation, which gives every page a share.

[[pagerank|PageRank]] proves why teleportation makes a ranking unique and how fast its power iteration converges. [[markov-chains|Markov Chains and Stationary Distributions]] establishes the stationary distributions on which SALSA's ranking rests. [[svd-in-statistics|The Singular Value Decomposition in Statistics]] proves the decomposition and the best low-rank approximation behind the rank-one reading of HITS, and [[latent-semantic-indexing|Latent semantic indexing]] keeps more than one pattern of the same decomposition for terms and documents. [[monitoring-websites|Monitoring websites]] turns from ranking what a crawl collects to the job most programs that fetch pages do: watching a handful of pages for changes.

## References

- Bharat, K., and Henzinger, M. R. (1998). Improved algorithms for topic distillation in a hyperlinked environment. In *Proceedings of SIGIR 1998*, 104–111.
- Kleinberg, J. M. (1999). Authoritative sources in a hyperlinked environment. *Journal of the ACM*, 46(5), 604–632. Author's version of the journal paper (cs.cornell.edu); section, theorem and proposition numbers follow it.
- Lempel, R., and Moran, S. (2000). The stochastic approach for link-structure analysis (SALSA) and the TKC effect. *Computer Networks*, 33(1–6), 387–401. WWW9 conference version, marked "Abridged Version", read as HTML through the Internet Archive (accessed 21 December 2026); section and proposition numbers follow it.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 18.2, 18.3 and 21.2–21.4. Cambridge University Press. Online edition (2009); equation and exercise numbers follow it.
