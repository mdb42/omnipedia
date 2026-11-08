---
title: PageRank
summary: Ranking pages by the links that point to them. The random surfer model, the transition and Google matrices, why teleportation guarantees a unique answer, power iteration and its rate of convergence, PageRank as a linear system, personalized PageRank, HITS, and the limits of link analysis, all worked through on a four-page example.
tags: information retrieval, link analysis, PageRank, web search
topic: web-crawling
---

The text-matching methods of the earlier topics, from [[tf-idf|TF-IDF]] to [[okapi-bm25|BM25]], score a page by its content. On the web, content is easy to manipulate and quality varies enormously, so early web search engines returned many pages that matched a query's words and were useless. The links between pages offered another kind of evidence. A link from one page to another is a small judgment by its author that the target is worth visiting. **PageRank** (Brin and Page, 1998; Page, Brin, Motwani, and Winograd, 1999) turns the whole web's links into a score of importance for each page, computed once from the link graph a [[what-a-web-crawler-does|crawler]] collects and used as one signal in [[how-web-search-answers-a-query|ranking]].

## The random surfer

PageRank is defined by a thought experiment. A surfer starts on a random page and clicks links forever. At each step, from the current page, the surfer picks one of its out-links at random and follows it. Over a long time, the surfer visits some pages much more often than others: pages with many in-links, and especially pages with in-links from pages that are themselves often visited. A page's PageRank is the long-run fraction of time the surfer spends there.

Following links alone does not quite work. A page with no out-links, called a **dangling** page, traps the surfer. A group of pages linking only to each other would capture the surfer forever, and pages that link into the group receive nothing back. The fix is **teleportation**: at each step, with probability $1 - d$, the surfer ignores the links and jumps to a page chosen uniformly at random from all $N$ pages. With probability $d$, called the **damping factor**, it follows a link as before. From a dangling page, it always teleports. Brin and Page used $d = 0.85$, so the surfer follows between five and six links, on average, between jumps.

## The formula

The PageRank of page $p$ is the probability of being there:

$$PR(p) = \frac{1 - d}{N} + d \sum_{q \to p} \frac{PR(q)}{L(q)},$$

where the sum is over pages $q$ that link to $p$ and $L(q)$ is the number of out-links of $q$. Each page divides its PageRank equally among the pages it links to, and every page also receives an equal share of the teleportation. The PageRanks of all pages sum to 1. Brin and Page's paper wrote the first term as $1 - d$, without dividing by $N$, while also stating that the PageRanks sum to 1. With that first term they sum to $N$ instead, which scales every value by $N$ but gives the same ranking.

The formula as written assumes every page has at least one out-link. A dangling page sends the surfer to a random page, so its PageRank is spread evenly over all $N$ pages, adding $d \sum_{q \text{ dangling}} PR(q)/N$ to every page.

The formula defines each page's PageRank in terms of the PageRanks of the pages that link to it, so it is not a recipe but a system of $N$ equations in $N$ unknowns. The rest of this article is about that system: how to write it compactly, why it has exactly one solution, and how to find it.

## The four-page example

A small graph is used throughout. Page $A$ links to $B$ and $C$, $B$ links to $C$, $C$ links to $A$, and $D$ links to $C$. Nothing links to $D$, and no page is dangling.

| Page | PageRank, $d = 0.85$ | Without teleportation |
|---|---|---|
| A | 0.373 | 0.400 |
| B | 0.196 | 0.200 |
| C | 0.394 | 0.400 |
| D | 0.038 | 0 |

$C$ ranks highest, with three in-links. $A$ has only one in-link, from $C$, but it is nearly as high, because $C$ gives all of its PageRank to $A$. A link from an important page that links to little else is worth a great deal. $D$ receives only its share of teleportation, $0.15/4 = 0.0375$. Without teleportation, $D$ would get nothing.

## The matrix formulation

Number the pages $1$ to $N$ and collect the link structure in a **transition matrix** $P$, with one row for each page:

$$P_{qp} = \begin{cases} 1/L(q) & \text{if } q \text{ links to } p, \\ 0 & \text{otherwise.} \end{cases}$$

Row $q$ gives the probabilities of moving from page $q$ to each page by following a link. A dangling page's row would be all zeros, so it is replaced by a row with every entry $1/N$. Every row of $P$ then sums to 1, which makes $P$ a **stochastic matrix**. For the example, with pages in the order $A, B, C, D$:

$$P = \begin{pmatrix} 0 & 1/2 & 1/2 & 0 \\ 0 & 0 & 1 & 0 \\ 1 & 0 & 0 & 0 \\ 0 & 0 & 1 & 0 \end{pmatrix}.$$

Teleportation mixes $P$ with a matrix whose entries are all $1/N$. The result is often called the **Google matrix**:

$$G = dP + \frac{1 - d}{N} \mathbf{1}\mathbf{1}^{\mathsf{T}},$$

where $\mathbf{1}$ is the column vector of $N$ ones. With $d = 0.85$, every entry of $P$ is multiplied by 0.85 and then increased by $0.15/4 = 0.0375$:

$$G = \begin{pmatrix} 0.0375 & 0.4625 & 0.4625 & 0.0375 \\ 0.0375 & 0.0375 & 0.8875 & 0.0375 \\ 0.8875 & 0.0375 & 0.0375 & 0.0375 \\ 0.0375 & 0.0375 & 0.8875 & 0.0375 \end{pmatrix}.$$

If $\pi$ is a row vector giving the probability of the surfer being at each page, one step of the walk turns it into $\pi G$. PageRank is the distribution that a step leaves unchanged:

$$\pi = \pi G, \qquad \sum_p \pi_p = 1.$$

Written out for one page, $\pi = \pi G$ is exactly the formula of the previous section. In the language of linear algebra, $\pi$ is a **left eigenvector** of $G$ with eigenvalue 1. In the language of probability, $G$ describes a **Markov chain** and $\pi$ is its **stationary distribution** (Manning, Raghavan, and Schütze, 2008, §21.2).

## Why there is exactly one answer

Every stochastic matrix has 1 as an eigenvalue, because $G\mathbf{1} = \mathbf{1}$. What needs showing is that there is a left eigenvector for that eigenvalue whose entries are all positive, that it is unique once scaled to sum to 1, and that the walk approaches it from any starting point. For a general link matrix none of this holds:

- **Pages can be unreachable.** In the example, nothing links to $D$, so a surfer who only follows links visits $D$ at most once, and its long-run share is 0.
- **Rank can be trapped.** If a group of pages links only within itself, a surfer who enters it never leaves, and the group absorbs all of the PageRank that flows into it. If the graph contains two such groups, there are infinitely many stationary distributions, one for each way of dividing the probability between them.
- **The walk can oscillate.** Two pages that link only to each other send a surfer who starts on the first to the second, then back, forever. The distribution alternates between $(1, 0)$ and $(0, 1)$ and never settles.

Teleportation removes all three problems at once. Every entry of $G$ is at least $(1 - d)/N > 0$, so from any page the surfer can reach any other page in a single step. The **Perron–Frobenius theorem** states that a matrix with all entries positive has an eigenvalue of largest modulus that is real, positive, and simple, with an eigenvector whose entries are all positive. For a stochastic matrix that eigenvalue is 1, and every other eigenvalue has modulus strictly less than 1. In Markov chain terms, $G$ is **irreducible**, since every page can reach every other, and **aperiodic**, since the walk does not cycle with a fixed period, and such a chain has a unique stationary distribution that it approaches from any start.

## Power iteration

For a matrix with billions of rows, solving the equations directly is out of the question. **Power iteration** applies the walk repeatedly instead: start from the uniform distribution $\pi^{(0)} = (1/N, \dots, 1/N)$ and compute $\pi^{(k+1)} = \pi^{(k)} G$ until the values stop changing. For the example:

| Iteration | A | B | C | D |
|---|---|---|---|---|
| 0 | 0.250 | 0.250 | 0.250 | 0.250 |
| 1 | 0.250 | 0.144 | 0.569 | 0.038 |
| 2 | 0.521 | 0.144 | 0.298 | 0.038 |
| 3 | 0.291 | 0.259 | 0.413 | 0.038 |
| 47 | 0.373 | 0.196 | 0.394 | 0.038 |

The early iterations swing back and forth as PageRank flows around the cycle from $A$ to $C$ and back, and the swings shrink at each step. $D$ settles immediately, since it receives only teleportation. With the stopping rule that the total change in the four values falls below $10^{-10}$, the computation ended after 47 iterations.

$G$ is never formed in practice. It is dense, with $N^2$ entries, while $P$ is sparse, with one entry for each link. Because the teleportation term adds the same amount to every page, each iteration can be computed as

$$\pi^{(k+1)} = d\, \pi^{(k)} P + \frac{1 - d}{N} \mathbf{1}^{\mathsf{T}},$$

which costs time proportional to the number of links, and adds the redistributed rank of dangling pages when there are any. The computation runs over the [[distributed-crawling|link graph]] that a connectivity server stores, and it is done offline. PageRank does not depend on the query, so it is computed once for the collection and stored with each page.

### How fast it converges

The error after $k$ iterations shrinks roughly in proportion to $\lvert \lambda_2 \rvert^k$, where $\lambda_2$ is the eigenvalue of $G$ with the second-largest modulus. Haveliwala and Kamvar (2003) proved that $\lvert \lambda_2 \rvert \le d$ for any link graph, so the damping factor bounds the rate of convergence. With $d = 0.85$, reducing the error by a factor of $10^{10}$ takes at most about 142 iterations.

Real graphs usually do better than the bound. The eigenvalues of the example's $G$ are $1$, $-0.425 \pm 0.425i$, and $0$. The second has modulus $0.601$, which is $0.85$ times the modulus $0.707$ of the corresponding eigenvalue of $P$. At that rate, a reduction by $10^{10}$ needs about 45 iterations, close to the 47 observed. The complex pair also explains the swings in the table. Complex eigenvalues make the error rotate as it shrinks, which appears as values that overshoot and come back.

The bound also shows the cost of a damping factor close to 1. Raising $d$ gives the link structure more weight relative to teleportation, but it slows convergence, and it makes the result more sensitive to small changes in the graph and to groups of pages that trap rank (Langville and Meyer, 2006).

## PageRank as a linear system

Because $\pi$ sums to 1, the teleportation term $\pi \frac{1-d}{N} \mathbf{1}\mathbf{1}^{\mathsf{T}}$ equals $\frac{1-d}{N}\mathbf{1}^{\mathsf{T}}$, and the eigenvector equation becomes a linear system:

$$\pi (I - dP) = \frac{1 - d}{N} \mathbf{1}^{\mathsf{T}}.$$

The matrix $I - dP$ is always invertible, since every eigenvalue of $dP$ has modulus at most $d < 1$. Solving the system for the example gives the same values as power iteration. For a small graph this is the simplest way to compute PageRank exactly.

Expanding the inverse as a series, $(I - dP)^{-1} = I + dP + d^2P^2 + \cdots$, gives an interpretation:

$$\pi = \frac{1 - d}{N} \sum_{k=0}^{\infty} d^k\, \mathbf{1}^{\mathsf{T}} P^k.$$

The surfer lands on a random page, then follows $k$ links before the next jump, with probability $(1-d)d^k$. A page's PageRank adds up all the paths that end at it, with paths of length $k$ discounted by $d^k$. Long chains of links count, but less than short ones. Power iteration computes this sum one term at a time.

## Personalized PageRank

Nothing requires the surfer to teleport uniformly, and Page, Brin, Motwani, and Winograd (1999) already proposed biasing the jump. Replacing the uniform jump with a probability vector $v$ over pages gives

$$G_v = dP + (1 - d)\, \mathbf{1} v^{\mathsf{T}}, \qquad \pi = (1 - d)\, v^{\mathsf{T}} (I - dP)^{-1}.$$

The surfer now always restarts from pages favored by $v$, and PageRank measures importance as seen from those pages. In the example, teleporting only to $A$ gives $(0.452, 0.192, 0.356, 0)$. $A$ rises, and $D$, which no path from $A$ reaches, falls to zero. Teleporting only to $D$ gives $(0.327, 0.139, 0.384, 0.150)$, with $D$ holding exactly the $1 - d = 0.15$ that the jumps deliver to it.

Haveliwala (2002) used this to compute **topic-sensitive PageRank**: a separate PageRank vector for each of a set of broad topics, each teleporting only to pages known to belong to its topic, combined at query time according to how well the query matches each topic. With $v$ concentrated on a single page, personalized PageRank measures how closely every other page is connected to that one, and it is widely used for recommendation and for finding related pages.

## HITS

Kleinberg (1999) proposed a related method, **HITS** (hyperlink-induced topic search), which gives each page two scores. A good **authority** is linked to by many good hubs, and a good **hub** links to many good authorities. With $A$ the adjacency matrix of the graph, $A_{qp} = 1$ if $q$ links to $p$, the authority scores $a$ and hub scores $h$ satisfy

$$a \propto A^{\mathsf{T}} h, \qquad h \propto A\, a.$$

Alternating the two updates, and rescaling after each, converges to the principal eigenvectors of $A^{\mathsf{T}}A$ for the authorities and $AA^{\mathsf{T}}$ for the hubs. There is no teleportation and no damping factor.

On the four-page example, the authority scores, scaled to sum to 1, converge to 0 for $A$, $1 - 1/\sqrt{2} \approx 0.293$ for $B$, and $1/\sqrt{2} \approx 0.707$ for $C$, with 0 for $D$. The hub scores are $\sqrt{2} - 1 \approx 0.414$ for $A$ and $0.293$ each for $B$ and $D$, with 0 for $C$. $C$ is the authority, linked from three hubs. $A$, which PageRank placed second, gets no authority at all. Its only in-link comes from $C$, and no page that links to $A$ also links to $B$ or $C$, so in $A^{\mathsf{T}}A$ page $A$ forms a separate block with eigenvalue 1, while the block for $B$ and $C$ has eigenvalue $2 + \sqrt{2} \approx 3.41$. The principal eigenvector lies entirely in the larger block. This tendency to settle on the most densely connected community and give zero to the rest is a known property of HITS.

HITS was designed to run on a small subgraph around the results of a query, so its scores are query-dependent, which makes them more specific to the topic than PageRank's but requires computation at query time (Manning, Raghavan, and Schütze, 2008, §21.3).

## Limits

PageRank measures popularity among link authors, which is not the same as relevance or quality. It is computed without regard to the query, so it can only reorder pages that text matching has already found. Its value also drew manipulation. **Link farms**, networks of pages that link to each other and to a target, and purchased links inflate a page's PageRank. Search engines introduced the `rel="nofollow"` link attribute in 2005, so that links in comments and advertisements could be excluded, and developed methods to detect link spam. In modern web search, PageRank is one of many signals, combined with text matching, anchor text, user behavior, and others in learned ranking functions.

The example's computations are in `tools/experiments/crawling/pagerank_math.py` in the site repository.

## References

- Brin, S., and Page, L. (1998). The anatomy of a large-scale hypertextual Web search engine. *Computer Networks and ISDN Systems*, 30(1–7), 107–117.
- Haveliwala, T. H. (2002). Topic-sensitive PageRank. In *Proceedings of WWW 2002*, 517–526.
- Haveliwala, T. H., and Kamvar, S. D. (2003). The second eigenvalue of the Google matrix. Technical report, Stanford University.
- Kleinberg, J. M. (1999). Authoritative sources in a hyperlinked environment. *Journal of the ACM*, 46(5), 604–632.
- Langville, A. N., and Meyer, C. D. (2006). *Google's PageRank and Beyond: The Science of Search Engine Rankings*. Princeton University Press.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 21. Cambridge University Press.
- Page, L., Brin, S., Motwani, R., and Winograd, T. (1999). The PageRank citation ranking: Bringing order to the Web. Technical report, Stanford InfoLab.
