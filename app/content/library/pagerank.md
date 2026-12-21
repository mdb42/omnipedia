---
title: PageRank
summary: Ranking pages by the links that point to them, worked through on a five-page web where a page with one in-link outranks one with three. The random surfer and the damping factor d (α = 1 − d in Manning, Raghavan and Schütze); the link matrix repaired for dangling pages and given teleportation; proofs that the answer exists, is unique and is positive; the eigenvalues that set power iteration's speed; the surfer as a Markov chain; PageRank as a linear system; personalized PageRank and when it is linear; HITS in brief; what links cannot measure. Worked problems adapted from Manning, Raghavan and Schütze.
tags: information retrieval, link analysis, PageRank, web search
parent: web-crawling
---

PageRank (Brin and Page, 1998) is the long-run share of time a random surfer spends on each page, following a random out-link with probability $d$, the damping factor, and otherwise jumping to a random page. For any web and any $d < 1$, this article proves that the scores exist, are unique and positive, that every eigenvalue of the Google matrix but 1 is $d$ times one of the repaired link matrix's, and that power iteration's error shrinks at least by the factor $d$ per step. On a five-page web with $d = 0.85$, $A$, with one in-link, scores 0.3171 against 0.3113 for $C$, with three. Limits: the scores ignore relevance and the query; link farms inflate them; on the real web, with many closed groups of pages, the rate $d$ is reached exactly.

Five pages are joined by six links. Page $A$ links to $B$ and $C$, $B$ links to $C$ and $E$, $C$ links only to $A$, $D$ links only to $C$, and $E$ links nowhere. Counting the links that arrive at each page makes $C$ the clear winner, with three, against one for $A$. Brin and Page (1998, §2.1.1) describe that count as the approach carried over to the web from the study of academic citations, counting "citations or backlinks to a given page", which "gives some approximation of a page's importance or quality". PageRank, the score this article computes, reverses the order: $A$ comes first, at 0.3171, and $C$ second, at 0.3113. Page $A$'s single in-link comes from $C$, which sends it everything $C$ has, while the three pages that link to $C$ each split their votes.

**PageRank** turns that observation into a definition: a page is important if important pages link to it, and each page's vote is divided equally among the pages it links to. Brin and Page (1998, §2.1.1; described in full by Page, Brin, Motwani and Winograd, 1999) present it as extending backlink counting in exactly these two ways, "by not counting links from all pages equally, and by normalizing by the number of links on a page". The problem they set out to solve was search quality. Search engines that rely on keyword matching, they wrote, "usually return too many low quality matches" (§1), and "'Junk results' often wash out any results that a user is interested in"; as of November 1997, they report, only one of the top four commercial search engines returned its own search page among the top ten results for its own name (§1.3.1). PageRank is computed once from the link graph a [[what-a-web-crawler-does|crawler]] collects and used as one signal among many in [[how-web-search-answers-a-query|ranking]].

This page assumes the link graph that [[distributed-crawling|Distributed Crawling and Connectivity Servers]] describes, and matrix products and eigenvalues. It is the home of PageRank, the Google matrix and its eigenvalues, the convergence bound for power iteration, personalized PageRank, and the five-page web $A$ to $E$, which [[hits|HITS: Hubs and Authorities]] reuses. The general theory of finite Markov chains, from existence of a stationary distribution to the ergodic theorem, is proved in [[markov-chains|Markov Chains and Stationary Distributions]]; this page proves only what PageRank's matrix needs. It follows Brin and Page (1998, §2.1) and Manning, Raghavan and Schütze (2008, §21.2), whose exercise numbers are those of their online edition. Every number about the five-page web and the small webs is computed by `tools/experiments/crawling/pagerank_math.py` and rounded as printed (four decimals unless fewer are shown); the figures are drawn by `tools/figures/pagerank.py`.

## The random surfer

PageRank is defined by a thought experiment. A surfer starts on a random page and clicks links forever. At each step, from the current page, the surfer picks one of its out-links at random and follows it. Over a long time, the surfer visits some pages much more often than others: pages with many in-links, and especially pages with in-links from pages that are themselves often visited. A page's PageRank is the long-run fraction of time the surfer spends there. Brin and Page (1998, §2.1.2) describe the surfer as one who "keeps clicking on links, never hitting 'back' but eventually gets bored and starts on another random page".

Following links alone does not quite work. A page with no out-links, called a **dangling** page, traps the surfer. A group of pages linking only to each other would capture the surfer forever, and pages that link into the group receive nothing back. The repair is **teleportation**: at each step, with probability $1 - d$, the surfer ignores the links and jumps to a page chosen uniformly at random from all $N$ pages. With probability $d$, called the **damping factor**, it follows a link as before. From a dangling page, it always teleports. Brin and Page (1998, §2.1.1) "usually set d to 0.85". On a web without dangling pages, the number of links followed between two jumps is then geometric: the surfer follows exactly $k$ links and then jumps with probability $(1-d)\,d^k$. Its mean is

$$\sum_{k=0}^{\infty} k\,(1-d)\,d^k = (1-d)\,d \sum_{k=1}^{\infty} k\,d^{k-1} = \frac{(1-d)\,d}{(1-d)^2} = \frac{d}{1-d} \approx 5.67,$$

using $\sum_{k \ge 1} k\,d^{k-1} = 1/(1-d)^2$, the derivative of the geometric series $\sum_{k \ge 0} d^k = 1/(1-d)$. So with $d = 0.85$ the surfer follows between five and six links, on average, before jumping. Dangling pages force extra jumps, so on a web that has them the mean is smaller. The damping factor is thus also a statement about how far along the links a page's influence reaches, a reading that returns below in the eigenvalues, the speed of computation and the series form of PageRank.

**The symbols $d$ and $\alpha$.** This article writes $d$ for the probability of following a link, as Brin and Page's formula does. Manning, Raghavan and Schütze (2008, §21.2) use the opposite parameter: their $\alpha$ is the probability of teleporting, so

$$\alpha = 1 - d, \qquad d = 0.85 \iff \alpha = 0.15.$$

Every formula here turns into theirs by replacing $d$ with $1 - \alpha$ and $1 - d$ with $\alpha$. They write that "Typically, $\alpha$ might be 0.1", which is $d = 0.9$. Brin and Page's own prose points the other way from their formula: their intuitive justification (1998, §2.1.2) calls $d$ "the probability at each page the 'random surfer' will get bored and request another random page", while in their formula $d$ multiplies the rank that arrives along links. This article follows the formula, which is the reading under which $d = 0.85$ means mostly following links. Other authors use other letters: Haveliwala and Kamvar (2003), for instance, write $c$. The symbol must be checked in each source before a number is compared.

## The formula

The random surfer's long-run share at each page satisfies one equation per page: a page is important if important pages link to it, and each page's vote is split equally among the pages it links to. The PageRank of page $p$ is the probability of being there:

$$PR(p) = \frac{1 - d}{N} + d \sum_{q \to p} \frac{PR(q)}{L(q)},$$

where the sum is over pages $q$ that link to $p$ and $L(q)$ is the number of out-links of $q$. Each page divides its PageRank equally among the pages it links to, and every page also receives an equal share of the teleportation. The PageRanks of all pages sum to 1. Brin and Page (1998, §2.1.1) wrote the first term as $1 - d$, without dividing by $N$, while also stating that "the sum of all Web pages' PageRanks will be one". With that first term the PageRanks sum to $N$ instead, which scales every value by $N$ and gives the same ranking.

The formula as written assumes every page has at least one out-link. A dangling page sends the surfer to a random page, so its PageRank is spread evenly over all $N$ pages, adding $d \sum_{q \text{ dangling}} PR(q)/N$ to every page.

The formula defines each page's PageRank in terms of the PageRanks of the pages that link to it. So it is not a recipe but a system of $N$ equations in $N$ unknowns. Whether that system has exactly one solution, and how to find it on billions of pages, are the questions the matrix form below answers. A web small enough to write the system out in full comes first.

## The five-page example

The five-page web is used throughout. Page $A$ links to $B$ and $C$, $B$ links to $C$ and $E$, $C$ links to $A$, and $D$ links to $C$. Page $E$ has no out-links, so it is dangling, and nothing links to $D$. Two of the difficulties PageRank has to handle on the real web appear here in miniature: a page that no link reaches, and a page that leads nowhere. The cycle $A \to C \to A$ makes the computation swing before it settles. A third difficulty, a group of pages that traps the surfer, gets its own tiny example in the next section.

{{figure: example-web.svg | The five-page web used throughout the article. Arrows are links. $E$ (dashed) has no out-links, so it is dangling, and $D$ has no in-links, so a surfer who only follows links never arrives there. Notice that $C$ has three in-links and $A$ only one.}}

**Example (more in-links means more PageRank).** On the five-page web it does not. Page $C$ has three in-links and $A$ has one, from $C$, yet $A$ has the higher PageRank, though narrowly: the solution below gives $0.3171$ for $A$ and $0.3113$ for $C$. Page $C$ collects rank from three pages, but it gives all of its own rank to $A$, while the pages linking to $C$ split theirs. What counts is how important the linking pages are and how many other pages share their votes.

### The equations, written out

With $N = 5$ and $d = 0.85$, every page receives $0.15/5 = 0.03$ from teleportation and $0.85/5 = 0.17$ of $E$'s PageRank from the dangling page. Call that common part $t = 0.03 + 0.17\,\pi_E$, writing $\pi_p$ for the PageRank of page $p$. A page with two out-links passes $0.85/2 = 0.425$ of its rank along each, and a page with one out-link passes $0.85$. The formula then gives one equation per page:

$$\begin{aligned}
\pi_A &= t + 0.85\,\pi_C, \\
\pi_B &= t + 0.425\,\pi_A, \\
\pi_C &= t + 0.425\,\pi_A + 0.425\,\pi_B + 0.85\,\pi_D, \\
\pi_D &= t, \\
\pi_E &= t + 0.425\,\pi_B.
\end{aligned}$$

Five equations of this kind are small enough to solve by hand. Since $\pi_D = t$, measure everything in units of $t$ and substitute downward. The second equation gives $\pi_B = t + 0.425\,\pi_A$. Putting that into the fifth gives $\pi_E = 1.425\,t + 0.180625\,\pi_A$, and into the third, $\pi_C = 2.275\,t + 0.605625\,\pi_A$. The first equation then reads $\pi_A = 2.93375\,t + 0.51478\,\pi_A$, so $\pi_A = 6.0462\,t$, and back-substitution gives

$$(\pi_A, \pi_B, \pi_C, \pi_D, \pi_E) = t\,(6.0462,\ 3.5697,\ 5.9368,\ 1,\ 2.5171).$$

The values must sum to 1, and the bracket sums to $19.0698$, so $t = 1/19.0698 = 0.0524$. As a check, $0.03 + 0.17\,\pi_E = 0.03 + 0.17 \times 2.5171 \times 0.0524 = 0.0524$, which is $t$ again. The equations fix the PageRanks only up to a common scale until the sum is imposed. This is the first sign that PageRank is an eigenvector, which is defined only up to scale.

The table gives the solution, and beside it the solution with $d = 1$, which keeps only the repair of the dangling page and drops teleportation. Values are rounded to four decimals; the exact fractions of the second column come from solving the same equations in rational arithmetic.

| Page | PageRank, $d = 0.85$ | Without teleportation |
|---|---|---|
| A | 0.3171 | 0.3415 (14/41) |
| B | 0.1872 | 0.1951 (8/41) |
| C | 0.3113 | 0.3171 (13/41) |
| D | 0.0524 | 0.0244 (1/41) |
| E | 0.1320 | 0.1220 (5/41) |

Page $A$ ranks highest on the five-page web even though it has a single in-link, from $C$: a link from an important page that links to little else is worth a great deal. Page $D$, which nothing links to, still gets $0.0524$: $0.03$ from teleportation and $0.17 \times 0.1320 = 0.0224$ from the dangling page $E$, whose surfer jumps to a random page.

### Where the rank flows

The PageRanks of the five-page web balance at every page, as following the rank along each link shows. At the PageRank vector, the rank sent along each link is $d\,\pi_q / L(q)$.

- $C$ sends $0.85 \times 0.3113 = 0.2646$ to $A$.
- $A$ sends $0.1348$ to each of $B$ and $C$.
- $B$ sends $0.0796$ to each of $C$ and $E$.
- $D$ sends $0.0446$ to $C$.
- $E$ sends $0.0224$ to every page, and teleportation adds $0.03$ to every page.

Page $A$'s PageRank is then $0.03 + 0.0224 + 0.2646 = 0.3170$, which is $0.3171$ before the parts are rounded. The other pages add up the same way. The balance holds at every page at once, which is what it means for the distribution to be stationary.

## What goes wrong without the fixes

The five-page solution used two fixes: $E$'s rank was spread over every page, and the surfer sometimes jumped. Teleportation and the repair of dangling pages are not refinements. Without them the computation fails, in two different ways, and both show up on tiny graphs.

{{figure: without-fixes.svg | Two tiny webs where following links alone fails. Left: $Z$ has no out-links, and after three steps of following links every page's probability is zero. Right: $Z$ and $W$ link only to each other, and they end up with all of the probability, while $X$ and $Y$ get nothing. Notice that the left web loses probability and the right web hoards it.}}

**A dangling page leaks rank.** In the left web, $X$ links to $Y$ and $Z$, $Y$ links to $Z$, and $Z$ links nowhere. The table starts the surfer uniformly and moves the probability along the links, as the formula does with $d = 1$:

| Step $k$ | X | Y | Z | Total |
|---|---|---|---|---|
| 0 | 0.333 | 0.333 | 0.333 | 1.000 |
| 1 | 0 | 0.167 | 0.500 | 0.667 |
| 2 | 0 | 0 | 0.167 | 0.167 |
| 3 | 0 | 0 | 0 | 0 |

Probability that reaches $Z$ has nowhere to go, so it disappears. The five-page example leaks the same way through $E$, only more slowly. Following its links only, the total probability falls from 1 to $0.80$ after one step, $0.70$ after two, $0.28$ after ten and $0.024$ after thirty. The total shrinks by a factor approaching $0.885$ per step, a number that reappears below as an eigenvalue. Sending a dangling page's rank to every page stops the leak. With that repair the left web has PageRanks $(0.182, 0.273, 0.545)$ without teleportation and $(0.198, 0.282, 0.521)$ with it.

**A spider trap absorbs rank.** In the right web, $X$ and $Y$ link to each other, $Y$ also links to $Z$, and $Z$ and $W$ link only to each other. Nothing is dangling, so no rank leaks, but once probability enters $\{Z, W\}$ it never leaves, as the table of the walk without teleportation shows:

| Step $k$ | X | Y | Z | W | In the trap |
|---|---|---|---|---|---|
| 0 | 0.250 | 0.250 | 0.250 | 0.250 | 0.500 |
| 1 | 0.125 | 0.250 | 0.375 | 0.250 | 0.625 |
| 2 | 0.125 | 0.125 | 0.375 | 0.375 | 0.750 |
| 5 | 0.031 | 0.062 | 0.469 | 0.438 | 0.906 |
| 10 | 0.008 | 0.008 | 0.492 | 0.492 | 0.984 |
| 20 | 0.000 | 0.000 | 0.500 | 0.500 | 1.000 |

The trap ends up with everything. Pages $X$ and $Y$, which link to each other and point a link into the trap, end with nothing: their combined share at step 20 is $0.0005$ and falling. Teleportation lets the surfer escape, but it undoes the trap only in part.

**Example (teleportation cuts a trap back to its share of the pages).** It does not. With $d = 0.85$, every step sends 15 percent of the probability to a page chosen at random, and half of those jumps land outside the trap, yet the trap's share does not fall to about one half, its share of the pages. With $d = 0.85$ the PageRanks of the right web are $(0.084, 0.109, 0.416, 0.391)$: the trap still holds $0.81$ of the rank, though $X$ and $Y$ keep a share. Teleportation limits what a trap can collect without removing its advantage; [What links can and cannot measure](#what-links-can-and-cannot-measure) returns to what that means for pages built to collect rank.

A web with two separate traps adds a third failure. The long-run answer depends on where the surfer starts, because a surfer who falls into one trap never sees the other. And two pages that link only to each other send a surfer who starts on the first to the second, then back, forever. Its distribution alternates between $(1, 0)$ and $(0, 1)$ and never settles. The matrix form below turns each of these failures into a statement about eigenvalues.

## From links to the Google matrix

The random surfer's moves can be written as a matrix, built in three stages. Number the pages $1$ to $N$ (here $A$ to $E$). Each stage is a matrix whose row $q$ says where a surfer on page $q$ goes next: the first follows links only, the second adds the dangling repair, and the third adds teleportation.

### Stage 1: the link matrix $H$

The **hyperlink matrix** $H$ has one row for each page:

$$H_{qp} = \begin{cases} 1/L(q) & \text{if } q \text{ links to } p, \\ 0 & \text{otherwise.} \end{cases}$$

Row $q$ gives the probabilities of moving from page $q$ to each page by following a link. For the five-page web, with rows and columns in the order $A, B, C, D, E$:

$$H = \begin{pmatrix} 0 & 1/2 & 1/2 & 0 & 0 \\ 0 & 0 & 1/2 & 0 & 1/2 \\ 1 & 0 & 0 & 0 & 0 \\ 0 & 0 & 1 & 0 & 0 \\ 0 & 0 & 0 & 0 & 0 \end{pmatrix}.$$

Let $\pi^{(k)}$ be a row vector giving the probability of the surfer being at each page after $k$ steps. Following one link turns it into $\pi^{(k)} H$. Entry $p$ of the product is $\sum_q \pi^{(k)}_q H_{qp}$, the probability arriving at $p$ from every page that links to it. This is the PageRank formula with $d = 1$ and no dangling term. The rows of $H$ sum to 1 except the last, which is all zeros because $E$ is dangling. That zero row is the leak: each step loses the probability that was at $E$.

### Stage 2: the stochastic matrix $S$

Replace each zero row with the uniform row $(1/N, \dots, 1/N)$. With $a$ the column vector that has a 1 for each dangling page and 0 elsewhere, here $a = (0, 0, 0, 0, 1)^{\mathsf{T}}$,

$$S = H + \frac{1}{N} a \mathbf{1}^{\mathsf{T}} = \begin{pmatrix} 0 & 1/2 & 1/2 & 0 & 0 \\ 0 & 0 & 1/2 & 0 & 1/2 \\ 1 & 0 & 0 & 0 & 0 \\ 0 & 0 & 1 & 0 & 0 \\ 1/5 & 1/5 & 1/5 & 1/5 & 1/5 \end{pmatrix},$$

where $\mathbf{1}$ is the column vector of $N$ ones. Every entry of $S$ is nonnegative and every row sums to 1, which makes $S$ a (row-)**stochastic matrix**: each row is a probability distribution over the next page. Total probability is now conserved, since $\pi S \mathbf{1} = \pi \mathbf{1} = 1$.

### Stage 3: the Google matrix $G$

Teleportation mixes $S$ with the matrix whose entries are all $1/N$:

$$G = dS + \frac{1 - d}{N} \mathbf{1}\mathbf{1}^{\mathsf{T}}.$$

With $d = 0.85$, every entry of $S$ is multiplied by $0.85$ and then increased by $0.15/5 = 0.03$. An entry of $1/2$ becomes $0.455$, an entry of $1$ becomes $0.88$, a zero becomes $0.03$, and the dangling row's $1/5$ becomes $0.17 + 0.03 = 0.2$:

$$G = \begin{pmatrix} 0.03 & 0.455 & 0.455 & 0.03 & 0.03 \\ 0.03 & 0.03 & 0.455 & 0.03 & 0.455 \\ 0.88 & 0.03 & 0.03 & 0.03 & 0.03 \\ 0.03 & 0.03 & 0.88 & 0.03 & 0.03 \\ 0.2 & 0.2 & 0.2 & 0.2 & 0.2 \end{pmatrix}.$$

Every row still sums to 1 (for the first, $0.03 \times 3 + 0.455 \times 2 = 1$), so $G$ is stochastic too, and now every entry is positive. One step of the full random surfer turns $\pi$ into $\pi G$. PageRank is the distribution that a step leaves unchanged:

$$\pi = \pi G, \qquad \sum_p \pi_p = 1.$$

Written out for one page, $\pi = \pi G$ is exactly the PageRank formula with the dangling term, and for the five-page web it is the five equations solved by hand. In the language of linear algebra, $\pi$ is a **left eigenvector** of $G$ with eigenvalue 1, which is the same as an ordinary (right) eigenvector of $G^{\mathsf{T}}$. In the language of probability, $G$ describes a **Markov chain** and $\pi$ is its **stationary distribution** (Manning, Raghavan and Schütze, 2008, §21.2.1–§21.2.2). Manning, Raghavan and Schütze (2008, §21.2.1) build the same matrix in four steps, with their teleport probability $\alpha = 1 - d$: replace each row of the adjacency matrix that has no 1s by $1/N$ in every entry, divide each other row by its number of 1s, multiply by $1 - \alpha$, and add $\alpha/N$ to every entry. With $\alpha = 0.15$ the result is the matrix $G$ above, entry for entry; the script checks this.

## Why there is exactly one answer

The equation $\pi = \pi G$ asks for an eigenvector of the Google matrix, and for any web and any $d < 1$ there is exactly one such eigenvector with entries summing to 1. Three things need showing:

- that the eigenvalue 1 exists;
- that there is an eigenvector for it with all entries positive;
- that this eigenvector is unique once scaled to sum to 1.

A fourth, that power iteration reaches it from any start, is shown in [How fast it converges](#how-fast-it-converges). The arguments below use only the definition of an eigenvalue and the triangle inequality.

### A stochastic matrix has eigenvalue 1

Because every row of $G$ sums to 1, multiplying $G$ by the all-ones column vector gives it back: $G\mathbf{1} = \mathbf{1}$. So $\mathbf{1}$ is a right eigenvector with eigenvalue 1. A matrix and its transpose have the same characteristic polynomial, $\det(\lambda I - G) = \det(\lambda I - G^{\mathsf{T}})$, so they have the same eigenvalues, and 1 is also an eigenvalue of $G^{\mathsf{T}}$. There is therefore some nonzero row vector $\pi$ with $\pi G = \pi$. The same holds for $S$, but not for $H$, whose zero row breaks $H\mathbf{1} = \mathbf{1}$.

No eigenvalue is larger than 1 in modulus. Suppose $Gx = \lambda x$ with $x \ne 0$, and let $i$ be an index where $\lvert x_i \rvert$ is largest. Row $i$ of the equation gives

$$\lvert \lambda \rvert\, \lvert x_i \rvert = \Big\lvert \sum_j G_{ij} x_j \Big\rvert \le \sum_j G_{ij} \lvert x_j \rvert \le \sum_j G_{ij} \lvert x_i \rvert = \lvert x_i \rvert,$$

using the triangle inequality, then $\lvert x_j \rvert \le \lvert x_i \rvert$, then the row sum. Dividing by $\lvert x_i \rvert$ gives $\lvert \lambda \rvert \le 1$. This argument uses only that the entries are nonnegative and the rows sum to 1, so it holds for $S$ as well.

### With positive entries, the eigenvector is unique and positive

The **Perron–Frobenius theorem** concerns matrices with all entries positive. Such a matrix has an eigenvalue of largest modulus that is real, positive, and simple, with an eigenvector whose entries are all positive. For a positive stochastic matrix such as $G$, the parts needed here follow in three short steps.

1. **Only $\lambda = 1$ lies on the unit circle, and its right eigenvectors are constant.** If $\lvert \lambda \rvert = 1$ in the chain of inequalities above, both inequalities must be equalities. The second is an equality only if $\lvert x_j \rvert = \lvert x_i \rvert$ for every $j$, because every $G_{ij}$ is positive and so every term counts. The first is an equality only if all the numbers $G_{ij} x_j$ point in the same direction in the complex plane. Equal moduli and equal directions mean all $x_j$ are equal, so $x$ is a multiple of $\mathbf{1}$, and then $Gx = x$ gives $\lambda = 1$.
2. **The left eigenvector is unique up to scale.** Step 1 shows that the solutions of $(G - I)x = 0$ form a one-dimensional space, so $G - I$ has rank $N - 1$. A matrix and its transpose have the same rank, so the solutions of $\pi (G - I) = 0$ also form a one-dimensional space. Every left eigenvector for eigenvalue 1 is a multiple of one vector, and requiring the entries to sum to 1 picks out one.
3. **That vector can be taken positive.** Let $\pi G = \pi$. For each page $p$, $\lvert \pi_p \rvert = \lvert \sum_q \pi_q G_{qp} \rvert \le \sum_q \lvert \pi_q \rvert G_{qp}$. Summing over $p$, the left side gives $\sum_p \lvert \pi_p \rvert$ and the right side gives $\sum_q \lvert \pi_q \rvert \sum_p G_{qp} = \sum_q \lvert \pi_q \rvert$, the same total. So every one of the inequalities is an equality, which with all $G_{qp} > 0$ means the nonzero $\pi_q$ all have the same sign. Choose it positive. Then $\pi_p = \sum_q \pi_q G_{qp}$ is a sum of nonnegative terms with at least one positive, so every $\pi_p > 0$.

The argument needed every entry of $G$ to be positive. Teleportation guarantees this, since every entry is at least $(1 - d)/N > 0$: from any page the surfer can reach any other page in a single step. Without it, each failure from the tiny webs breaks one of the steps:

- **Pages can be unreachable.** Following links in $H$, nothing ever arrives at $D$, so a surfer who only follows links visits $D$ at most once, and its long-run share is 0. The positivity in step 3 fails.
- **Rank can be trapped.** If the graph contains two traps, there are infinitely many stationary distributions, one for each way of dividing the probability between them, and step 2 fails. In the language of Markov chains, such a chain has two **irreducible closed subsets**: sets of states that the chain never leaves and that contain no smaller such set. Haveliwala and Kamvar (2003, Theorem 3 in their appendix) quote a result of Isaacson and Madsen: the multiplicity of the eigenvalue 1 of a stochastic matrix equals the number of them.
- **The walk can oscillate.** For the two pages that only link to each other, the link matrix has eigenvalues $1$ and $-1$. The eigenvalue $-1$ is on the unit circle, step 1 fails, and the part of the distribution along its eigenvector flips sign every step and never decays.

In Markov chain terms, $G$ is **irreducible**: every page can reach every other. It is also **aperiodic**: the walk does not cycle with a fixed period. Such a chain has a unique stationary distribution that it approaches from any start. Manning, Raghavan and Schütze (2008, §21.2.1, Theorem 21.1) state this for chains they call ergodic and draw the same conclusion for the walk with teleporting, without proof; [[markov-chains|Markov Chains and Stationary Distributions]] proves it for every finite chain (its Theorems 3 and 6). The proof on this page does not rely on the general theorem. For $G$, uniqueness and positivity are proved in the three steps above, and convergence from any start is proved in [How fast it converges](#how-fast-it-converges).

The five-page web is, by luck, well behaved even without teleportation. The dangling repair gives $E$ a link to every page, including itself, and every page can reach $E$ (through $B$), so $S$ is irreducible, and the self-step makes it aperiodic. That is why the column "without teleportation" in the five-page table has a unique answer. A web with a spider trap, which the dangling repair does not touch, has no such luck.

## The eigenvalues of the example

Teleportation leaves the eigenvalue 1 of the repaired link matrix in place and multiplies every other eigenvalue by $d$, as the five-page web shows and the derivation after it proves for any web. The characteristic polynomial of $S$ for the five-page web, computed in exact fractions, factors as

$$\det(\lambda I - S) = (\lambda - 1)\left(\lambda^4 + \tfrac{4}{5}\lambda^3 + \tfrac{1}{5}\lambda^2 + \tfrac{1}{20}\right).$$

The factor $\lambda - 1$ is the eigenvalue every stochastic matrix has. The quartic has two complex-conjugate pairs of roots. The table gives the eigenvalues of the three matrices, rounded to four decimals:

| Matrix | Eigenvalues | Moduli |
|---|---|---|
| $H$ | $0.8846$, $-0.4423 \pm 0.2949i$, $0$, $0$ | 0.8846, 0.5316, 0 |
| $S$ | $1$, $-0.5542 \pm 0.3417i$, $0.1542 \pm 0.3069i$ | 1, 0.6511, 0.3434 |
| $G$, $d = 0.85$ | $1$, $-0.4711 \pm 0.2904i$, $0.1311 \pm 0.2608i$ | 1, 0.5534, 0.2919 |

The largest eigenvalue of $H$ is $0.8846$, the real root of $\lambda^3 - \lambda/2 - 1/4$, and it is less than 1 because $H$ loses probability at $E$. This is the factor by which the total probability shrank per step in the leak through $E$. Repairing the dangling row lifts the top eigenvalue to exactly 1. Every other eigenvalue of $S$ lies strictly inside the unit circle, as expected for an irreducible, aperiodic chain.

Comparing the rows for $S$ and $G$ shows the pattern: apart from the eigenvalue 1, each eigenvalue of $G$ is exactly $0.85$ times an eigenvalue of $S$. For instance $0.85 \times (-0.5542 + 0.3417i) = -0.4711 + 0.2904i$, and $0.85 \times 0.6511 = 0.5534$.

**Example (another damping factor).** If the damping factor were $0.5$ instead of $0.85$, the modulus of the second eigenvalue of $G$ for the five-page web would be about $0.3255$, which is $0.5 \times 0.6511$. The eigenvalues of $S$ do not depend on $d$, so only the factor changes. With $d = 0.95$ it would be $0.6185$. This second modulus matters because it sets how fast power iteration converges, as [How fast it converges](#how-fast-it-converges) shows.

{{figure: eigenvalues.svg | Eigenvalues of $S$ (circles) and of $G$ with $d = 0.85$ (squares) in the complex plane. Notice that teleportation keeps the eigenvalue 1 where it is and pulls every other eigenvalue toward the origin by the factor $d$, so all of them end up inside the dashed circle of radius 0.85.}}

### Why every other eigenvalue shrinks by $d$

The pattern holds for every graph and every teleportation distribution. Here is the idea: in a basis whose first vector is $\mathbf{1}$, teleportation changes only the first row of the matrix, and everything else in $G$ is then $d$ times the corresponding part of $S$.

**The formal version.** Let $v$ be the teleportation distribution, a column vector of nonnegative entries summing to 1 (uniform, $v = \mathbf{1}/N$, for ordinary PageRank), so that $G = dS + (1-d)\mathbf{1}v^{\mathsf{T}}$. Choose any invertible matrix $Q$ whose first column is $\mathbf{1}$, and write $Q = (\mathbf{1} \mid X)$.

1. Since $S\mathbf{1} = \mathbf{1}$, the first column of $Q^{-1} S Q$ is $Q^{-1}\mathbf{1}$, which is the first unit vector $e_1$ (because $Q e_1 = \mathbf{1}$). So $Q^{-1} S Q$ is block upper triangular, $\begin{pmatrix} 1 & b^{\mathsf{T}} \\ 0 & T \end{pmatrix}$ for some row $b^{\mathsf{T}}$ and $(N-1) \times (N-1)$ block $T$. Its eigenvalues, which are those of $S$, are 1 together with the eigenvalues $\lambda_2, \dots, \lambda_N$ of $T$.
2. For the teleportation term, $Q^{-1}\mathbf{1}v^{\mathsf{T}}Q = e_1 (v^{\mathsf{T}}Q) = e_1 (v^{\mathsf{T}}\mathbf{1},\ v^{\mathsf{T}}X) = \begin{pmatrix} 1 & v^{\mathsf{T}}X \\ 0 & 0 \end{pmatrix}$, using $v^{\mathsf{T}}\mathbf{1} = 1$. All of it sits in the first row.
3. Adding the two with weights $d$ and $1-d$,
$$Q^{-1} G Q = \begin{pmatrix} 1 & d\,b^{\mathsf{T}} + (1-d)\,v^{\mathsf{T}}X \\ 0 & d\,T \end{pmatrix}.$$
The eigenvalues of $G$ are therefore 1 and $d\lambda_2, \dots, d\lambda_N$.

Since $S$ is stochastic, every $\lvert \lambda_i \rvert \le 1$, so every eigenvalue of $G$ other than the first has modulus at most $d$. Haveliwala and Kamvar (2003, Theorem 1) proved this bound, $\lvert \lambda_2(G) \rvert \le d$, for any stochastic $S$ and any teleportation distribution, by a different argument. They also proved (Theorem 2) that equality holds whenever the chain of $S$ has at least two irreducible closed subsets. The derivation above shows why: two such subsets make the eigenvalue 1 of $S$ appear twice, once in $T$, and $d$ times it is $d$. They point out that the web graph contains many such subsets, so on the real web $\lvert \lambda_2 \rvert = d$ exactly. The right panel of the convergence figure in [How fast it converges](#how-fast-it-converges) is a small web where this happens.

### The eigenvector, normalized

A numerical eigenvalue routine (numpy's `eig` applied to $G^{\mathsf{T}}$) returns the eigenvector of the five-page web's $G$ for eigenvalue 1 scaled to unit Euclidean length:

$$x = (0.6308,\ 0.3724,\ 0.6194,\ 0.1043,\ 0.2626).$$

Any multiple of $x$ is an equally valid eigenvector, and a routine may as easily return $-x$. Dividing by the sum of the entries, $1.9895$, gives the probability vector

$$\pi = (0.3171,\ 0.1872,\ 0.3113,\ 0.0524,\ 0.1320),$$

the PageRank found by hand. Dividing $x$ by its fourth entry instead gives $(6.046, 3.570, 5.937, 1, 2.517)$, the vector in units of $t$ of the hand solution. The hand solution, the eigenvector routine and power iteration are three routes to the same vector.

## Power iteration

On a web of billions of pages, PageRank is found by applying the surfer's step over and over, because solving the equations directly is out of the question at that size. Brin and Page (1998, §2.1.1) report that PageRank "corresponds to the principal eigenvector of the normalized link matrix of the Web", that it "can be calculated using a simple iterative algorithm", and that it could be computed for 26 million pages "in a few hours on a medium size workstation". **Power iteration** starts from the uniform distribution $\pi^{(0)} = (1/N, \dots, 1/N)$ and computes $\pi^{(k+1)} = \pi^{(k)} G$ until the values stop changing. The table traces it on the five-page web with $d = 0.85$. Its last column is the $L_1$ distance $\lVert \pi^{(k)} - \pi \rVert_1 = \sum_p \lvert \pi^{(k)}_p - \pi_p \rvert$ to the final answer:

| $k$ | A | B | C | D | E | Error |
|---|---|---|---|---|---|---|
| 0 | 0.2000 | 0.2000 | 0.2000 | 0.2000 | 0.2000 | 0.4568 |
| 1 | 0.2340 | 0.1490 | 0.4040 | 0.0640 | 0.1490 | 0.2425 |
| 2 | 0.3987 | 0.1548 | 0.2725 | 0.0553 | 0.1187 | 0.1691 |
| 3 | 0.2818 | 0.2196 | 0.3324 | 0.0502 | 0.1160 | 0.1071 |
| 4 | 0.3323 | 0.1695 | 0.3055 | 0.0497 | 0.1431 | 0.0526 |
| 5 | 0.3140 | 0.1955 | 0.3098 | 0.0543 | 0.1263 | 0.0205 |
| 6 | 0.3148 | 0.1849 | 0.3142 | 0.0515 | 0.1346 | 0.0109 |
| 8 | 0.3150 | 0.1883 | 0.3126 | 0.0523 | 0.1317 | 0.0049 |
| 40 | 0.3171 | 0.1872 | 0.3113 | 0.0524 | 0.1320 | $< 10^{-10}$ |

The first step can be checked by hand from $G$. Starting from $0.2$ everywhere, page $C$ receives $0.2 \times (0.455 + 0.455 + 0.03 + 0.88 + 0.2) = 0.404$, the sum of column $C$ of $G$ times $0.2$. $D$ receives $0.2 \times (0.03 \times 4 + 0.2) = 0.064$.

{{figure: power-iteration.svg | Power iteration on the five-page example with $d = 0.85$, from the uniform start. Notice that each page's probability overshoots and comes back, $C$ up then $A$ up, as rank flows around the cycle $A \to C \to A$, and the swings shrink until each line meets its PageRank (dotted).}}

The early iterations swing back and forth as PageRank flows around the cycle from $A$ to $C$ and back. After step 1, $C$ holds $0.404$, collected from three in-links. At step 2 it passes almost all of that to $A$, which jumps to $0.399$ while $C$ falls. With the stopping rule that the total change in the five values falls below $10^{-10}$, the computation ended after 40 iterations.

The Google matrix $G$ is never formed in practice. It is dense, with $N^2$ entries, while $H$ is sparse, with one entry for each link. Because the dangling repair and the teleportation term each add the same amount to every page, each iteration can be computed from $H$ alone:

$$\pi^{(k+1)} = d\, \pi^{(k)} H + \frac{d\,\pi^{(k)} a + 1 - d}{N} \mathbf{1}^{\mathsf{T}},$$

where $\pi^{(k)} a$ is the total probability currently on dangling pages. This costs time proportional to the number of links; the script checks that five steps of it agree with five steps using $G$. The computation runs over the [[distributed-crawling|link graph]] that a connectivity server stores, and it is done offline. PageRank does not depend on the query, so it is computed once for the collection and stored with each page. A crawler can also use it before the crawl is finished: [[crawler-architecture|Crawler Architecture]] reports experiments that ordered a crawl by PageRank computed on the part of the web fetched so far.

{{demo: pagerank-flow | Power iteration on the five-page web. Each press of Step applies $\pi \leftarrow \pi G$ once: node sizes show the current probabilities and arrow widths the rank sent along each link. Move the damping slider to see convergence slow as $d$ approaches 1, or add and remove links (removing $C \to A$ makes $C$ dangling) and watch the rank redistribute. The readout compares the distance to PageRank with the bound $d^j$ times the distance when the iteration was last reset or changed, $j$ steps earlier.}}

### How fast it converges

Power iteration's error shrinks at least by the factor $d$ at every step, from any start and on any web, and a short calculation proves it. Subtract $\pi = \pi G$ from $\pi^{(k+1)} = \pi^{(k)} G$ and expand $G$:

$$\pi^{(k+1)} - \pi = d\,(\pi^{(k)} - \pi)\,S + \frac{1-d}{N}\,\big((\pi^{(k)} - \pi)\mathbf{1}\big)\,\mathbf{1}^{\mathsf{T}}.$$

Both vectors sum to 1, so $(\pi^{(k)} - \pi)\mathbf{1} = 0$ and the teleportation term vanishes. Multiplying a row vector $e$ by a stochastic matrix cannot increase its $L_1$ norm, since $\sum_p \lvert \sum_q e_q S_{qp} \rvert \le \sum_q \lvert e_q \rvert \sum_p S_{qp} = \sum_q \lvert e_q \rvert$. Therefore

$$\lVert \pi^{(k+1)} - \pi \rVert_1 \le d\, \lVert \pi^{(k)} - \pi \rVert_1, \qquad \lVert \pi^{(k)} - \pi \rVert_1 \le d^k\, \lVert \pi^{(0)} - \pi \rVert_1.$$

The error shrinks by at least the factor $d$ at every step, from any starting distribution and on any graph. This also proves that the iteration converges to $\pi$ from every start, the fourth property listed in [Why there is exactly one answer](#why-there-is-exactly-one-answer). With $d = 0.85$, reducing the error by a factor of $10^{10}$ takes at most $\ln 10^{-10} / \ln 0.85 \approx 142$ iterations, however large the web. The script checks the bound at every step up to 199 on the five-page web for $d = 0.5$, $0.85$, $0.95$ and $0.99$.

**Example (40 iterations where the bound allows 142).** The bound allows up to 142 iterations for a $10^{10}$ reduction at $d = 0.85$, and the five-page example stopped after 40. The bound is not wrong: it is a guarantee, not a prediction, and an iteration may beat it. Over many steps the error shrinks in proportion to $\lvert \lambda_2 \rvert^k$, where $\lambda_2$ is the eigenvalue of $G$ with the second-largest modulus.

**The asymptotic rate, derived.** Suppose $G$ has $N$ distinct eigenvalues $\lambda_1 = 1, \lambda_2, \dots, \lambda_N$, as the five-page web's does. Then $G$ can be diagonalized. Let $v_i$ be a right eigenvector for $\lambda_i$ (a column, $G v_i = \lambda_i v_i$) and $w_i$ a left eigenvector (a row, $w_i G = \lambda_i w_i$), scaled so that $w_i v_i = 1$. Left and right eigenvectors for different eigenvalues are orthogonal: $\lambda_i\, w_i v_j = (w_i G) v_j = w_i (G v_j) = \lambda_j\, w_i v_j$, so $w_i v_j = 0$ when $\lambda_i \ne \lambda_j$. The rows $w_i$ form a basis, so the start can be written $\pi^{(0)} = \sum_i c_i w_i$, and multiplying on the right by $v_j$ picks out $c_j = \pi^{(0)} v_j$. Each multiplication by $G$ multiplies the term along $w_i$ by $\lambda_i$:

$$\pi^{(k)} = \pi^{(0)} G^k = \sum_{i=1}^{N} c_i\, \lambda_i^k\, w_i.$$

The first term is $\pi$ itself. Indeed $v_1 = \mathbf{1}$, so $c_1 = \pi^{(0)}\mathbf{1} = 1$, and $w_1$ is the left eigenvector for eigenvalue 1 with $w_1 \mathbf{1} = 1$, which is $\pi$. Therefore

$$\pi^{(k)} - \pi = \sum_{i=2}^{N} c_i\, \lambda_i^k\, w_i,$$

a sum of terms that shrink like $\lvert \lambda_i \rvert^k$. The slowest, with $\lvert \lambda_2 \rvert$, sets the pace, unless the start happens to have $c_2 = 0$. The script checks this expansion against the iterates of the five-page web at $k = 0, 1, 5$ and $20$. When eigenvalues repeat, $G$ may not be diagonalizable, and the term for $\lambda_2$ can carry an extra polynomial factor in $k$. The rate is then still $\lvert \lambda_2 \rvert^k$ up to that factor, a consequence of the Jordan normal form of $G$ that this page does not derive.

For the five-page web $\lvert \lambda_2 \rvert = 0.85 \times 0.6511 = 0.5534$, and a reduction by $10^{10}$ needs about $\ln 10^{-10} / \ln 0.5534 \approx 39$ iterations, close to the 40 observed. The eigenvalue $\lambda_2$ is complex, and complex eigenvalues make the error rotate as it shrinks, which appears as values that overshoot and come back. The rotation also makes the error fall unevenly. In the power-iteration table, the ratio of successive errors varies between $0.39$ and $0.73$ in the first eight steps, while over many steps its geometric average approaches $0.5534$.

The bound $d$ itself is reached on some webs, as the convergence figure's right panel shows.

{{figure: convergence.svg | Error of power iteration per step on a log scale, for three damping factors (solid lines), against the bound $d^k$ times the initial error (dashed lines of the same color). Compare the slopes of solid and dashed lines in each panel. Left: on the five-page example the error falls faster than the bound, at the rate $0.6511\,d$ set by the second eigenvalue, until it reaches rounding level. Right: on a web with two spider traps ($X$ links to $Y$ and $Z$, and $Y \leftrightarrow W$ and $Z \leftrightarrow V$ are traps), started from $(0.6, 0.1, 0.1, 0.1, 0.1)$, the error falls at exactly the bound's rate, parallel to its dashed line, because the second eigenvalue is $d$ itself.}}

On the two-trap web, $S$ has eigenvalues $1, 1, -1, -1, 0$, and $G$ has $1, d, -d, -d, 0$. Real web graphs are like the right panel, since they contain many traps. So the asymptotic rate of PageRank's convergence on the web is $d$ exactly, independent of the size of the graph (Haveliwala and Kamvar, 2003, §5).

The bound also shows the cost of a damping factor close to 1. Raising $d$ gives the link structure more weight relative to teleportation, but it has two costs. It slows convergence, and it narrows the gap between 1 and $\lvert \lambda_2 \rvert$, which on a web with two or more closed groups of pages is exactly $1 - d$. Haveliwala and Kamvar (2003) connect that gap to stability: it governs how much the stationary distribution can change under a perturbation of the chain, so a damping factor near 1 leaves PageRank more sensitive to small changes in the graph.

## The random surfer as a Markov chain

The matrix $G$ describes the random surfer exactly: $G_{qp}$ is the probability that a surfer on page $q$ is on page $p$ one step later. By the rules of probability, the entries of $G^k$ are the probabilities of going from $q$ to $p$ in exactly $k$ steps. A surfer whose position is uncertain, with distribution $\pi^{(0)}$, has distribution $\pi^{(0)} G^k$ after $k$ steps. Power iteration is literally the evolution of the surfer's probability distribution, one click at a time. The general theory of such chains is in [[markov-chains|Markov Chains and Stationary Distributions]]; this section checks two of its results on the five-page web.

**Example (two clicks from $D$).** A surfer who starts on $D$ for certain is most likely to be on $A$ two clicks later, with probability $0.783$. Row $D$ of $G$ is $(0.03, 0.03, 0.88, 0.03, 0.03)$, since a surfer on $D$ almost certainly moves to $C$. Row $D$ of $G^2$ is $(0.783, 0.048, 0.086, 0.035, 0.048)$, since from $C$ the surfer almost certainly moves on to $A$.

The start still matters after two clicks, and it stops mattering as $k$ grows. Because power iteration converges to $\pi$ from every start, every row of $G^k$ approaches $\pi$. By $G^{10}$, row $D$ is $(0.315, 0.190, 0.312, 0.053, 0.130)$. The largest difference between any entry of $G^k$ and the corresponding entry of $\pi$ is $0.57$ for $k = 1$, $0.046$ for $k = 5$, $0.0029$ for $k = 10$, and $9 \times 10^{-6}$ for $k = 20$.

The definition in [The random surfer](#the-random-surfer) was the long-run fraction of time spent on a page, not a probability at one moment. The **ergodic theorem** for Markov chains says that for an irreducible chain the two agree. The fraction of the first $n$ steps that a single surfer spends on page $p$ converges to $\pi_p$ as $n$ grows, with probability 1. Manning, Raghavan and Schütze (2008, §21.2.1) state it as part of their Theorem 21.1, without proof. It is proved for irreducible chains in Norris's textbook (1997, §1.10, Theorem 1.10.2), under the name ergodic theorem, and in [[markov-chains|Markov Chains and Stationary Distributions]] (its Theorem 7). The rest of this article does not depend on it: its results concern the distribution $\pi^{(k)}$, not the path of one surfer. The theorem's claim can be checked on the five-page web by simulation. A surfer followed the rules for 100,000 steps with $d = 0.85$, and the run was repeated 30 times with different random seeds. The table gives the fraction of its time spent on each page (median over the 30 runs, with the interquartile range):

| Page | Simulated share, median (IQR) | PageRank |
|---|---|---|
| A | 0.3173 (0.3170 to 0.3177) | 0.3171 |
| B | 0.1870 (0.1867 to 0.1874) | 0.1872 |
| C | 0.3113 (0.3109 to 0.3119) | 0.3113 |
| D | 0.0524 (0.0521 to 0.0527) | 0.0524 |
| E | 0.1318 (0.1313 to 0.1327) | 0.1320 |

The simulated surfer agrees with the eigenvector to within the run-to-run variation: every PageRank lies inside the simulated interquartile range. Simulation is a poor way to compute PageRank, since its error falls only as the inverse square root of the number of steps. But it confirms that the eigenvector means what the thought experiment says. Markov chain Monte Carlo runs the same argument in reverse: it builds a chain whose stationary distribution is a posterior distribution, and estimates posterior averages by averages along one simulated path ([[markov-chain-monte-carlo|Markov Chain Monte Carlo]]).

## PageRank as a linear system

Because $\pi$ sums to 1, PageRank also solves a linear system, which for a small graph gives it exactly. The teleportation term $\pi \frac{1-d}{N} \mathbf{1}\mathbf{1}^{\mathsf{T}}$ equals $\frac{1-d}{N}\mathbf{1}^{\mathsf{T}}$, and the eigenvector equation becomes

$$\pi (I - dS) = \frac{1 - d}{N} \mathbf{1}^{\mathsf{T}}.$$

The matrix $I - dS$ is always invertible when $d < 1$, since every eigenvalue of $dS$ has modulus at most $d < 1$, so $I - dS$ cannot have eigenvalue 0.

**Example (the same system without teleportation).** With $d = 1$ the system becomes $\pi (I - S) = 0$, and it cannot be solved by inverting $I - S$. The identity $S\mathbf{1} = \mathbf{1}$ gives $(I - S)\mathbf{1} = 0$, so $I - S$ is never invertible. The equation then fixes $\pi$ at best up to scale, as the hand solution's factor $t$ was, and the sum condition must be added separately. With $d < 1$ it is built into the right-hand side.

Solving the system for the five-page web gives the same values as power iteration. Solving it in exact rational arithmetic gives $\pi_A = 1877600/5921921$, with the same denominator for the other four. For a small graph this is the simplest way to compute PageRank exactly. The five equations solved by hand are this system written out.

The system can also be written with the sparse $H$ in place of $S$. Solving $x (I - dH) = \frac{1}{N}\mathbf{1}^{\mathsf{T}}$ and dividing $x$ by the sum of its entries gives the same $\pi$. The dangling term only adds a multiple of $\mathbf{1}^{\mathsf{T}}$ to the right-hand side, and the final normalization absorbs it.

Expanding the inverse as a series, $(I - dS)^{-1} = I + dS + d^2S^2 + \cdots$, gives an interpretation:

$$\pi = \frac{1 - d}{N} \sum_{k=0}^{\infty} d^k\, \mathbf{1}^{\mathsf{T}} S^k.$$

The surfer lands on a random page, then follows $k$ links before the next jump, with probability $(1-d)d^k$. A page's PageRank adds up all the paths that end at it, with paths of length $k$ discounted by $d^k$. Long chains of links count, but less than short ones, and how much less is set by $d$ alone. Power iteration computes this sum one term at a time.

## Personalized PageRank

PageRank need not teleport to every page alike: if the jumps favor some pages, the same construction gives importance as seen from those pages. Brin and Page (1998, §2.1.2) already name the variation of adding the damping term "to a single page, or a group of pages", and write that it "allows for personalization and can make it nearly impossible to deliberately mislead the system in order to get a higher ranking". Page, Brin, Motwani and Winograd (1999, §6) proposed biasing the jump. Replacing the uniform jump with a probability vector $v$ over pages, and sending the surfer from a dangling page according to $v$ as well, gives

$$G_v = d\,(H + a v^{\mathsf{T}}) + (1 - d)\, \mathbf{1} v^{\mathsf{T}}, \qquad \pi \propto v^{\mathsf{T}} (I - dH)^{-1}.$$

The second form follows as in [PageRank as a linear system](#pagerank-as-a-linear-system): $\pi = \pi G_v$ gives $\pi (I - dH) = (d\,\pi a + 1 - d)\, v^{\mathsf{T}}$, a scalar times $v^{\mathsf{T}}$, and normalizing removes the scalar. The surfer now always restarts from pages favored by $v$, and PageRank measures importance as seen from those pages. On the five-page web with $d = 0.85$, teleporting only to $A$ gives $(0.452, 0.192, 0.274, 0, 0.082)$. Page $A$ rises, and $D$, which no path from $A$ reaches, falls to zero.

**Example (a page that receives every jump holds only the jumps' 0.15).** It holds more. With $d = 0.85$, every jump lands on $D$, and a surfer on a page with links jumps with probability $1 - d = 0.15$. Teleporting only to $D$ gives $(0.290, 0.123, 0.341, 0.194, 0.052)$, so $D$'s PageRank is $0.194$, above $0.15$, because the surfer who reaches the dangling page $E$ is also sent back to $D$. Some implementations keep the uniform jump for dangling pages while personalizing the rest, which gives slightly different numbers.

Haveliwala (2002) used personalization to compute **topic-sensitive PageRank**. Each of a set of broad topics gets its own PageRank vector, which teleports only to pages known to belong to that topic. At query time the vectors are combined according to how well the query matches each topic. With $v$ concentrated on a single page, personalized PageRank measures how closely every other page is connected to that one. The eigenvalue analysis in [Why every other eigenvalue shrinks by d](#why-every-other-eigenvalue-shrinks-by-d) holds for any $v$ (with $H + a v^{\mathsf{T}}$ in the role of $S$), so the convergence bound $d^k$ applies to personalized PageRank too.

### Why vectors can be combined

Combining precomputed personalized PageRank vectors at query time works because, under a stated convention, personalized PageRank is linear in the teleport distribution $v$. The convention: keep the dangling rows fixed, so that $S$ does not depend on $v$ (a dangling page sends the surfer to a uniformly random page whatever $v$ is), and let only the teleport step follow $v$: $G_v = dS + (1-d)\mathbf{1}v^{\mathsf{T}}$. This is a choice made here. Manning, Raghavan and Schütze's topic-specific surfer (2008, §21.2.3) teleports to the topic's pages "with a teleport operation as before", and since their teleport operation is also what a dangling page invokes (§21.2), the natural reading is that their dangling pages jump to the topic's pages too. Under the fixed convention the stationary vector satisfies $\pi_v = \pi_v G_v = d\,\pi_v S + (1-d)(\pi_v \mathbf{1})\,v^{\mathsf{T}}$, and $\pi_v \mathbf{1} = 1$, so

$$\pi_v (I - dS) = (1-d)\,v^{\mathsf{T}}, \qquad \pi_v = (1-d)\,v^{\mathsf{T}}(I - dS)^{-1}.$$

The right-hand side is a fixed matrix applied to $v$. So for teleport distributions $s$ and $p$ and any $q$ between 0 and 1,

$$\pi_{qs + (1-q)p} = q\,\pi_s + (1-q)\,\pi_p.$$

Manning, Raghavan and Schütze (2008, §21.2.3, Equation 21.7) use this identity to build the vector of a user whose interests are 60 percent sports and 40 percent politics from the two topic vectors, and leave its proof to their Exercises 21.16 to 21.18. It holds exactly under the fixed convention above, and also on any graph with no dangling page, where the two conventions are the same walk. Under the convention in which dangling pages jump according to $v$, on a graph that has dangling pages, it is not exact, as the next example shows. Jeh and Widom (2003, §3) state the same fact as their Linearity Theorem and build personalized vectors from single-page vectors, which they call basis vectors. On the five-page web with $d = 0.85$ and fixed dangling rows, teleporting only to $A$ gives $(0.409, 0.191, 0.286, 0.017, 0.098)$ and only to $D$ gives $(0.296, 0.138, 0.334, 0.162, 0.071)$. Teleporting to $A$ with probability 0.6 and to $D$ with 0.4 gives $(0.364, 0.169, 0.305, 0.075, 0.087)$, which is 0.6 times the first plus 0.4 times the second. Averaging the five single-page vectors gives back the ordinary PageRank.

**Example (a common misstatement).** "Personalized PageRank is linear in $v$" is exact only under the fixed convention, or when no page is dangling. When dangling pages jump according to $v$ as well, as in the definition of $G_v$ at the start of [Personalized PageRank](#personalized-pagerank) and on the natural reading of Manning, Raghavan and Schütze's walk, the matrix in the role of $S$ changes with $v$, and only the unnormalized vector $v^{\mathsf{T}}(I - dH)^{-1}$ is linear. On the five-page web the 60/40 teleport then gives $(0.3824, 0.1625, 0.3025, 0.0835, 0.0691)$, while 0.6 and 0.4 times the two single-page vectors give $(0.3872, 0.1645, 0.3006, 0.0778, 0.0699)$. The true vector is still a mixture of the two, with weights $0.571$ and $0.429$ in place of 0.6 and 0.4, because the two unnormalized vectors have different sums.

Personalized PageRank has outlived web search as a way to rank the nodes of a graph by closeness to a set of seeds. One retrieval system for language models, HippoRAG (Gutiérrez, Shu, Gu, Yasunaga and Su, 2024), runs it over a graph of noun phrases extracted from a document collection, seeded at the nodes that match the entities named in the question (§2.3). Entity linking has a similar use: [[entity-linking|Entity Linking]] describes a method that runs a random walk, similar to topic-sensitive PageRank, over a graph of mentions and candidate entities.

## HITS in brief

HITS, the other classical method of link analysis, gives each page two scores where PageRank gives one, and on the five-page web it gives page $A$ no authority at all. Kleinberg (1999) proposed **HITS** (hyperlink-induced topic search). A good **authority** is linked to by many good hubs, and a good **hub** links to many good authorities. [[hits|HITS: Hubs and Authorities]] treats the method in full: the query-time subgraph it runs on, the proof that its iteration converges, a worked example, and its comparison with PageRank. This section keeps only what the comparison on the five-page web needs.

Let $M$ be the adjacency matrix of the graph, with $M_{qp} = 1$ if $q$ links to $p$ (the letter $A$ already names a page here). The authority scores $x$ and hub scores $y$ satisfy

$$x \propto M^{\mathsf{T}} y, \qquad y \propto M x.$$

Alternating the two updates, and rescaling after each, is power iteration on $M^{\mathsf{T}}M$ for the authorities and on $MM^{\mathsf{T}}$ for the hubs. Started from all ones, it converges to an eigenvector of each matrix for its largest eigenvalue, as [[hits|HITS: Hubs and Authorities]] proves. There is no teleportation and no damping factor.

**Example (HITS on the five-page web).** PageRank placed $A$ first on the five-page web, but HITS gives $A$ no authority at all. The authority scores, scaled to sum to 1, converge to $1/\sqrt{3} \approx 0.577$ for $C$, $(3 - \sqrt{3})/6 \approx 0.211$ each for $B$ and $E$, and 0 for $A$ and $D$. The hub scores are $(\sqrt{3} - 1)/2 \approx 0.366$ each for $A$ and $B$, $2 - \sqrt{3} \approx 0.268$ for $D$, and 0 for $C$ and $E$. Page $C$ is the authority, linked from three hubs.

Page $A$ gets nothing because its only in-link comes from $C$, and $C$ links to nothing else, so no page that links to $A$ also links to $B$, $C$ or $E$. In $M^{\mathsf{T}}M$, whose $(p, p')$ entry counts the pages linking to both $p$ and $p'$, page $A$ forms a separate block with eigenvalue 1, while the block for $B$, $C$ and $E$,

$$\begin{pmatrix} 1 & 1 & 0 \\ 1 & 3 & 1 \\ 0 & 1 & 1 \end{pmatrix},$$

has eigenvalues $2 + \sqrt{3} \approx 3.73$, $1$ and $2 - \sqrt{3}$. The principal eigenvector, proportional to $(1, 1 + \sqrt{3}, 1)$ on that block, lies entirely in the larger block. Kleinberg (1999, §6) describes the method as, "in a sense, finding the most densely linked collection of hubs and authorities" in the graph. Lempel and Moran (2000, §5.1) named the resulting bias toward small, densely linked groups the tightly knit community (TKC) effect.

HITS was designed to run on a small subgraph around the results of a query, so its scores are query-dependent. That makes them more specific to the topic than PageRank's, but requires computation at query time (Manning, Raghavan and Schütze, 2008, §21.3).

## What links can and cannot measure

PageRank measures popularity among link authors, which is not the same as relevance or quality. It is computed without regard to the query, so it can only reorder pages that text matching has already found. Manning, Raghavan and Schütze (2008, §21.2) describe a web search engine computing, for each query, a composite score that "combines hundreds of features such as cosine similarity ... and term proximity ..., together with the PageRank score", with the combination learned by the machine-learned scoring of their §15.4.1; [[learning-to-rank|Learning to Rank]] treats such learned combinations. PageRank also treats every link alike, whatever the link says; [[knowledge-graphs|Knowledge Graphs]] gives each edge a named relation and queries the site's own link graph by pattern.

**Link farms**, networks of pages that collude by linking to each other and to a target, raise a page's score (Manning, Raghavan and Schütze, 2008, §21.4), and Page, Brin, Motwani and Winograd (1999, §6.1) already named buying links on important sites as a form of manipulation. The spider-trap web shows the mechanism on a small scale: a closed pair of pages kept $0.81$ of the rank in a four-page web even with teleportation at $d = 0.85$. Haveliwala and Kamvar (2003) observe that each pair of such closed structures gives $G$ an eigenvector with eigenvalue $d$, and suggest that these eigenvectors may help in detecting link spam. Google's account (Google Search Central, 2019) is that the `rel="nofollow"` link attribute "was introduced as a means to help fight comment spam" nearly 15 years before 2019, and that Google at first "would not count any link marked this way" as a signal in its search algorithms. The post (10 September 2019) says that the attributes now work as hints for ranking, and that nofollow would become a hint for crawling and indexing on 1 March 2020.

## Terms used on this page

- **Random surfer:** the imagined reader who follows a random out-link at each step, or jumps; a page's PageRank is the long-run share of the surfer's time spent there.
- **Dangling page:** a page with no out-links; the surfer always jumps from it.
- **Teleportation:** the surfer's jump to a page chosen at random (uniformly for ordinary PageRank, by a distribution $v$ for personalized PageRank).
- **Damping factor $d$:** the probability of following a link rather than jumping; Manning, Raghavan and Schütze's teleport probability is $\alpha = 1 - d$.
- **Spider trap:** a group of pages that link only to one another, so a surfer who enters it without teleportation never leaves; in Markov chain terms, a closed subset of states.
- **Stochastic matrix:** a matrix of nonnegative entries whose rows each sum to 1; the link matrix with dangling rows repaired, $S$, is one.
- **Google matrix $G$:** $dS + \frac{1-d}{N}\mathbf{1}\mathbf{1}^{\mathsf{T}}$, the surfer's full transition matrix; PageRank is its left eigenvector for eigenvalue 1, scaled to sum to 1.
- **Stationary distribution:** a probability vector that one step of the chain leaves unchanged.
- **Power iteration:** repeated multiplication of a distribution by $G$ until it stops changing.
- **Personalized PageRank:** PageRank with teleportation to a chosen distribution $v$ instead of to every page alike.

## Worked problems

The five problems below are adapted from the exercises of Manning, Raghavan and Schütze (2008, §21.2, Exercises 21.6, 21.8, 21.9, 21.10 and 21.16 to 21.18, numbered as in their online edition). The first two use new graphs and new numbers; the others are proofs, checked on the five-page web. They state the teleport probability $\alpha$; each solution says which $d = 1 - \alpha$ that is.

**Problem 1 (adapted from Exercise 21.6).** A web of three pages has the links $1 \to 2$, $2 \to 3$, $3 \to 1$ and $3 \to 2$. Write the transition matrix of the walk with teleporting for $\alpha = 0$, $\alpha = 1/4$ and $\alpha = 1$, find the steady state for $\alpha = 1/4$, and say what the walk does from page 1 in each case.

No page is dangling, so $S = H$. Pages 1 and 2 have one out-link each, to 2 and to 3; page 3 has two, to 1 and 2:

$$S = \begin{pmatrix} 0 & 1 & 0 \\ 0 & 0 & 1 \\ 1/2 & 1/2 & 0 \end{pmatrix}.$$

The transition matrix is $P = (1 - \alpha)S + \frac{\alpha}{3}\mathbf{1}\mathbf{1}^{\mathsf{T}}$, which is $G$ with $d = 1 - \alpha$.

(a) $\alpha = 0$ ($d = 1$): $P = S$, the walk without teleporting.

(b) $\alpha = 1/4$ ($d = 3/4$): every entry of $S$ is multiplied by $3/4$ and $1/12$ is added. An entry of 1 becomes $3/4 + 1/12 = 5/6$, an entry of $1/2$ becomes $3/8 + 1/12 = 11/24$, and a zero becomes $1/12$:

$$P = \begin{pmatrix} 1/12 & 5/6 & 1/12 \\ 1/12 & 1/12 & 5/6 \\ 11/24 & 11/24 & 1/12 \end{pmatrix}.$$

(c) $\alpha = 1$ ($d = 0$): every entry is $1/3$. The surfer ignores the links.

For the steady state in (b), write the PageRank formula for each page, with $(1 - d)/N = 1/12$ and $d = 3/4$:

$$\pi_1 = \tfrac{1}{12} + \tfrac{3}{8}\pi_3, \qquad \pi_2 = \tfrac{1}{12} + \tfrac{3}{4}\pi_1 + \tfrac{3}{8}\pi_3, \qquad \pi_3 = \tfrac{1}{12} + \tfrac{3}{4}\pi_2.$$

The first equation says $\tfrac{3}{8}\pi_3 = \pi_1 - \tfrac{1}{12}$. Substituting this into the second gives $\pi_2 = \tfrac{3}{4}\pi_1 + \pi_1 = \tfrac{7}{4}\pi_1$, and then the third gives $\pi_3 = \tfrac{1}{12} + \tfrac{21}{16}\pi_1$. Putting that back into the first, $\pi_1 = \tfrac{1}{12} + \tfrac{1}{32} + \tfrac{63}{128}\pi_1$, so $\tfrac{65}{128}\pi_1 = \tfrac{11}{96}$ and $\pi_1 = 44/195$. Then $\pi_2 = 77/195$ and $\pi_3 = 74/195$:

$$\pi = (44/195,\ 77/195,\ 74/195) \approx (0.2256,\ 0.3949,\ 0.3795).$$

The three sum to 1, which the formula's constant term $1/12$ already assumed. Page 2 comes first: it receives page 1's whole vote and half of page 3's. Power iteration from page 1, $(1, 0, 0)$, gives $(1/12, 5/6, 1/12)$, then $(11/96, 17/96, 17/24)$, then $(67/192, 167/384, 83/384)$, swinging toward the steady state. The eigenvalues of $P$ are 1 and $-3/8 \pm 3i/8$, which are $3/4$ times the eigenvalues $-1/2 \pm i/2$ of $S$, as the derivation in [Why every other eigenvalue shrinks by d](#why-every-other-eigenvalue-shrinks-by-d) requires; their modulus $0.53$ sets the rate.

In case (a) the walk from page 1 still settles, unlike a walk around a single cycle. It moves $(0, 1, 0)$, $(0, 0, 1)$, $(1/2, 1/2, 0)$, $(0, 1/2, 1/2)$, $(1/4, 1/4, 1/2)$, and converges to $(1/5, 2/5, 2/5)$, the solution of $\pi = \pi S$. The graph has cycles of lengths 3 ($1 \to 2 \to 3 \to 1$) and 2 ($2 \to 3 \to 2$), so the walk has no period, and every entry of $S^t$ is positive from $t = 5$ on. In case (c) every start reaches $(1/3, 1/3, 1/3)$ in one step.

**Problem 2 (adapted from Exercise 21.8).** A Markov chain has states $A$, $B$, $C$ and $D$. From $A$ the next state is $B$, and from $B$ it is $C$. From $C$ it is $A$ with probability $p$ and $D$ with probability $1 - p$. From $D$ it is $A$. For which values of $p$ in $[0, 1]$ is the chain ergodic?

It is ergodic exactly for $0 < p < 1$. Manning, Raghavan and Schütze (2008, §21.2.1) call a chain ergodic if there is a time $T_0$ such that every state can be reached from every state at every later time, that is, every entry of $P^t$ is positive for all $t > T_0$.

- **$p = 1$.** The chain cycles $A \to B \to C \to A$ and never reaches $D$ from $A$, $B$ or $C$. It is not ergodic.
- **$p = 0$.** The chain cycles $A \to B \to C \to D \to A$. Started in $A$, it is in $A$ only at times that are multiples of 4, so no $T_0$ exists. It is not ergodic.
- **$0 < p < 1$.** Every state reaches every other, and there are two cycles through $A$: $A \to B \to C \to A$ of length 3 and $A \to B \to C \to D \to A$ of length 4. Combining them, the chain can return to $A$ after 3, 4, 6, 7 and 8 steps, and after every number of steps from 6 on, because every integer $t \ge 6$ is a sum of 3s and 4s ($6 = 3 + 3$, $7 = 3 + 4$, $8 = 4 + 4$, and adding 3 to these covers every larger number). Any state reaches $A$ in at most 2 steps, and $A$ reaches any state in at most 3 steps. So for every $t \ge 11$, a path of exactly $t$ steps joins any state to any other: go to $A$, circle back to $A$ for the right number of steps (at least 6), and go on. The argument gives $t \ge 11$; a direct computation of the powers of $P$ for $p = 0.2$, $0.5$ and $0.9$ finds every entry positive from $t = 10$ on, and no power positive for $p = 0$ or $1$.

For $0 < p < 1$ the steady state solves $\pi_B = \pi_A$, $\pi_C = \pi_B$ and $\pi_D = (1 - p)\pi_C$, giving $\pi = (1, 1, 1, 1 - p)/(4 - p)$, which is $(2/7, 2/7, 2/7, 1/7) \approx (0.2857, 0.2857, 0.2857, 0.1429)$ for $p = 0.5$.

**Problem 3 (adapted from Exercise 21.9).** Show that for any directed graph, the Markov chain of the random walk with teleporting is ergodic.

With a teleport probability $\alpha = 1 - d > 0$, every entry of the transition matrix $G$ is at least $(1 - d)/N > 0$: from any page the surfer reaches any page in one step by teleporting. A product of matrices with all entries positive has all entries positive, since each entry of the product is a sum of products of positive numbers. So every entry of $G^t$ is positive for every $t \ge 1$, and the definition of ergodic holds with $T_0 = 0$. Nothing about the graph was used. Teleporting makes the chain ergodic whatever the links are.

**Problem 4 (adapted from Exercise 21.10).** Show that the PageRank of every page is at least $\alpha/N$. What does this imply about the differences between PageRank values as $\alpha$ approaches 1?

Write the stationary equation for one page $p$, with $\alpha = 1 - d$:

$$\pi_p = \sum_q \pi_q G_{qp} = d \sum_q \pi_q S_{qp} + \frac{1 - d}{N} \sum_q \pi_q = d \sum_q \pi_q S_{qp} + \frac{1-d}{N}.$$

The first term is a sum of nonnegative numbers, so $\pi_p \ge (1 - d)/N = \alpha/N$. On the five-page web with $d = 0.85$ the bound is $0.03$ and the smallest PageRank is $D$'s $0.0524$.

The same equation bounds each PageRank from above: $\sum_q \pi_q S_{qp} \le \sum_q \pi_q = 1$, so $\pi_p \le d + (1-d)/N$. Every PageRank therefore lies between $\alpha/N$ and $\alpha/N + (1 - \alpha)$, an interval of width $1 - \alpha$. As $\alpha$ approaches 1 the interval shrinks to the single value $1/N$: the PageRanks all approach $1/N$ and the differences between pages vanish. A surfer who almost always teleports is almost uniformly distributed, and the links cease to matter. On the five-page web with $\alpha = 0.99$ the PageRanks lie between $0.198$ and $0.202$.

**Problem 5 (adapted from Exercises 21.16 to 21.18).** Every page has a sports PageRank $\pi_s$ and a politics PageRank $\pi_p$, computed with the same teleport probability $\alpha$. A user's interests are a fraction $q$ sports and $1 - q$ politics. Show that the steady state of the walk that, on a teleport step, jumps to a sports page with probability $q$ and to a politics page with probability $1 - q$ is $q\,\pi_s + (1 - q)\,\pi_p$.

Let $s$ and $p$ be the teleport distributions over sports pages and over politics pages. The user's walk teleports according to $v = q\,s + (1-q)\,p$, which is again a probability distribution. The identity is exact under a condition the exercise leaves unstated: either the graph has no dangling page, or dangling pages jump by a fixed rule that does not depend on the topic. If a dangling page teleports like any other, to the topic's pages, the identity fails on a graph with dangling pages. The five-page web is such a graph: its 60/40 walk is a mixture of the two single-page vectors with weights $0.571$ and $0.429$, not 0.6 and 0.4, as [Why vectors can be combined](#why-vectors-can-be-combined) shows. We prove the identity under the condition. With the dangling rows fixed (or absent), the steady state for any teleport distribution $v$ is $\pi_v = (1-d)\,v^{\mathsf{T}}(I - dS)^{-1}$, as derived in that section. Substituting $v$,

$$\pi_v = (1-d)\,\big(q\,s + (1-q)\,p\big)^{\mathsf{T}}(I - dS)^{-1} = q\,(1-d)\,s^{\mathsf{T}}(I - dS)^{-1} + (1-q)\,(1-d)\,p^{\mathsf{T}}(I - dS)^{-1} = q\,\pi_s + (1-q)\,\pi_p.$$

The steady state exists and is unique because $I - dS$ is invertible, which needed only $d < 1$. For each page $i$ this reads $\pi_v(i) = q\,\pi_s(i) + (1-q)\,\pi_p(i)$. The five-page check in [Why vectors can be combined](#why-vectors-can-be-combined), with $A$ in the role of sports, $D$ in the role of politics and $q = 0.6$, is an instance.

## The damping factor sets how much the links decide

The guarantees this page proves for every web all come from the step that ignores the links. Because the surfer jumps with probability $1 - d > 0$, every entry of the Google matrix is positive, so there is exactly one PageRank vector and every page has a positive share; every eigenvalue but the first is $d$ times an eigenvalue of the link matrix with dangling pages repaired, and power iteration's error falls at least by the factor $d$ per step; and $I - dS$ is invertible, so the answer is a sum over paths discounted by $d$ per link. The same $d$ fixes how much the links are allowed to say. On the five-page web with $d = 0.85$, $A$'s one in-link from $C$ outranks $C$'s three, and a closed pair of pages in a four-page web keeps 0.81 of the rank; as $d$ approaches 0 every page tends to $1/N$ and the links cease to matter; as $d$ approaches 1 the guarantees weaken: on the real web, whose many traps make the error fall by exactly the factor $d$ per step, convergence slows, and a trap or a missing link weighs more in the answer (at $d = 1$ two traps leave it undecided). Some webs, such as the five-page web, have a unique answer even at $d = 1$; only $d < 1$ guarantees one on every web.

[[hits|HITS: Hubs and Authorities]] computes two scores per page on a small graph built for one query, proves that its iteration converges with no damping factor at all, and shows what that costs when the graph falls into pieces. [[markov-chains|Markov Chains and Stationary Distributions]] proves the general theory used here for every finite chain and runs the random surfer on this site's own link graph, where a surfer without teleportation is caught by three pages. [[monitoring-websites|Monitoring Websites]] turns from the crawl of billions of pages to the job most programs that fetch pages do: watching a handful of pages and reporting when something changes.

## References

- Brin, S., and Page, L. (1998). The anatomy of a large-scale hypertextual Web search engine. *Computer Networks and ISDN Systems*, 30(1–7), 107–117.
- Google Search Central (2019). *Evolving "nofollow": new ways to identify the nature of links*. Google Search Central Blog, 10 September 2019. developers.google.com/search/blog/2019/09/evolving-nofollow-new-ways-to-identify (accessed 21 December 2026).
- Gutiérrez, B. J., Shu, Y., Gu, Y., Yasunaga, M., and Su, Y. (2024). HippoRAG: Neurobiologically inspired long-term memory for large language models. In *Advances in Neural Information Processing Systems 37 (NeurIPS 2024)*.
- Haveliwala, T. H. (2002). Topic-sensitive PageRank. In *Proceedings of WWW 2002*, 517–526.
- Haveliwala, T. H., and Kamvar, S. D. (2003). The second eigenvalue of the Google matrix. Technical report, Stanford University.
- Jeh, G., and Widom, J. (2003). Scaling personalized web search. In *Proceedings of WWW 2003*, 271–279.
- Kleinberg, J. M. (1999). Authoritative sources in a hyperlinked environment. *Journal of the ACM*, 46(5), 604–632.
- Lempel, R., and Moran, S. (2000). The stochastic approach for link-structure analysis (SALSA) and the TKC effect. *Computer Networks*, 33(1–6), 387–401.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 21. Cambridge University Press. Exercise numbers and quotations follow the online edition (2009).
- Norris, J. R. (1997). *Markov Chains*. Cambridge University Press. §1.10 from the author's online copy.
- Page, L., Brin, S., Motwani, R., and Winograd, T. (1999). The PageRank citation ranking: Bringing order to the Web. Technical report, Stanford InfoLab.
