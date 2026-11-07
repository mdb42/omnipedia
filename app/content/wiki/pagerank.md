---
title: PageRank
summary: Ranking pages by the links that point to them. The random surfer model, teleportation and the damping factor, computing PageRank by power iteration, a four-page example, PageRank on this site's link graph, HITS, and the limits of link analysis.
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

where the sum is over pages $q$ that link to $p$ and $L(q)$ is the number of out-links of $q$. The formula as written assumes every page has at least one out-link. With dangling pages, each one's PageRank is spread evenly over all pages, adding $d \sum_{q \text{ dangling}} PR(q)/N$ to every page. Each page divides its PageRank equally among the pages it links to, and every page also receives an equal share of the teleportation. The PageRanks of all pages sum to 1. Brin and Page's paper wrote the first term as $1 - d$, without dividing by $N$, which scales every value by $N$ but gives the same ranking.

In the language of probability, the surfer is a **Markov chain**, and PageRank is its **stationary distribution**. Teleportation makes the chain able to reach every page from every other and prevents it from cycling with a fixed period, and these two properties guarantee that a unique stationary distribution exists (Manning, Raghavan, and Schütze, 2008, §21.2).

## Computing it

The equations for all pages can be solved by **power iteration**. Start with every page at $1/N$, apply the formula to every page to get new values, and repeat until the values stop changing. Each iteration costs time proportional to the number of links, and convergence takes tens of iterations. Because PageRank is query-independent, it is computed offline from the [[distributed-crawling|link graph]] and stored with each page, so it adds nothing to the cost of answering a query.

### A four-page example

Page $A$ links to $B$ and $C$, $B$ links to $C$, $C$ links to $A$, and $D$ links to $C$. Nothing links to $D$.

| Page | PageRank, $d = 0.85$ | Without teleportation |
|---|---|---|
| A | 0.373 | 0.400 |
| B | 0.196 | 0.200 |
| C | 0.394 | 0.400 |
| D | 0.038 | 0 |

$C$ ranks highest, with three in-links. $A$ has only one in-link, from $C$, but it is nearly as high, because $C$ gives all of its PageRank to $A$. A link from an important page that links to little else is worth a great deal. $D$ receives only its share of teleportation, $0.15/4 = 0.0375$. Without teleportation, $D$ would get nothing, and in a larger graph the problems of dangling pages and closed groups would appear. Power iteration with $d = 0.85$ converged in 47 iterations, stopping when the total change in the values fell below $10^{-10}$.

## PageRank on this site

The link graph from the [[crawler-architecture|crawl of this site]], made before this topic was written, with 82 pages and 1,115 links, gives these top PageRanks with $d = 0.85$. The values converged in 50 iterations.

| Page | PageRank |
|---|---|
| Academics | 0.163 |
| Home | 0.107 |
| CSC 790 course page | 0.071 |
| CSC 742 course page | 0.037 |
| ENG 684 course page | 0.037 |
| Vector Space Model (topic) | 0.018 |
| Retrieval Evaluation (topic) | 0.017 |
| Text Processing and Indexing (topic) | 0.016 |
| Probabilistic Retrieval (topic) | 0.016 |
| Text Classification (topic) | 0.015 |

If every page had the same PageRank, each would have $1/82 \approx 0.012$. The ranking follows the site's structure. The home and Academics pages are linked from every page's navigation menu, 81 in-links each. Academics ranks above the home page, though both have the same in-links, because the home page's only link to another page on the site is to Academics, so it passes its whole share there, while Academics divides its PageRank among the home page and the three course pages. The course pages come next, and below them the topic pages, which collect links from their own articles and from related topics. Most individual articles rank below the topic pages.

On one small site, PageRank mostly recovers the navigation hierarchy that the site's author designed. On the web as a whole, where links cross between millions of independent authors, the same computation finds pages that many people have chosen to link to, which is far more informative.

## HITS

Kleinberg (1999) proposed a related method, **HITS** (hyperlink-induced topic search), which gives each page two scores. A good **authority** is linked to by many good hubs, and a good **hub** links to many good authorities. The scores are computed by alternating the two definitions until they converge. HITS was designed to run on a small subgraph around the results of a query, so its scores are query-dependent, which makes them more specific to the topic than PageRank's but requires computation at query time (Manning, Raghavan, and Schütze, 2008, §21.3).

## Limits

PageRank measures popularity among link authors, which is not the same as relevance or quality. It is computed without regard to the query, so it can only reorder pages that text matching has already found. Its value also drew manipulation. **Link farms**, networks of pages that link to each other and to a target, and purchased links inflate a page's PageRank. Search engines introduced the `rel="nofollow"` link attribute in 2005, so that links in comments and advertisements could be excluded, and developed methods to detect link spam. In modern web search, PageRank is one of many signals, combined with text matching, anchor text, user behavior, and others in learned ranking functions.

The computation is in `tools/experiments/crawling/sitecrawl.py` and `examples.py` in the site repository.

## References

- Brin, S., and Page, L. (1998). The anatomy of a large-scale hypertextual Web search engine. *Computer Networks and ISDN Systems*, 30(1–7), 107–117.
- Kleinberg, J. M. (1999). Authoritative sources in a hyperlinked environment. *Journal of the ACM*, 46(5), 604–632.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 21. Cambridge University Press.
- Page, L., Brin, S., Motwani, R., and Winograd, T. (1999). The PageRank citation ranking: Bringing order to the Web. Technical report, Stanford InfoLab.
