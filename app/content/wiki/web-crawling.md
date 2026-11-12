---
title: Web Crawling
summary: How search engines and other programs gather pages from the web. What a crawler must and should do, politeness and robots.txt, crawler architecture and the URL frontier, duplicate detection, freshness, the deep web, distributed crawling and connectivity servers, PageRank, and monitoring individual sites.
tags: information retrieval, web crawling, web search
type: topic
course: csc-790
---

Every topic so far has started from a collection that already exists. The thesis student's Arctic documents and the 10,788 Reuters stories were on disk before the first query was typed. On the web, someone has to build the collection first, by downloading pages one at a time from millions of servers that owe the downloader nothing. How does a program gather such a collection without harming the servers, without drowning in copies and traps, and while knowing what it has missed?

A **web crawler** is the program that does this. It starts from a few known pages, fetches them, extracts their links, and follows those links to new pages, indefinitely.

Stated that way, crawling is breadth-first search on a graph, and a toy crawler takes an afternoon to write. The difficulty is everything around the search:

- The graph is effectively infinite, since programs generate pages on demand.
- The servers belong to other people, who may not want to be visited often or at all.
- Much of the web is copied, and much of it changes after it has been fetched.
- Much of it cannot be reached by following links at all.

A crawler that runs for months has to cope with all of it without harming the sites it visits.

The course treated crawling briefly, as the stage that feeds the indexing and ranking methods of the earlier topics. This topic follows the same outline in four steps:

1. **What a crawler does.** The crawl loop, and the two duties every crawler has: to survive the web and to be polite to it.
2. **How a crawler is built.** The modules a URL passes through, the frontier that orders the crawl, the test that spots copies, and the schedule for revisiting pages.
3. **The web beyond the crawl.** What links cannot reach, how a crawl is spread over many machines, and the link analysis that a crawl makes possible.
4. **In practice.** The case most people meet: a small, polite program that watches a few specific pages for changes.

Two small examples recur. A six-page toy web, with a university, a library and an endless calendar, shows the crawl loop and its traps. A crawl of this site's own pages, run on a local copy, shows the same steps on real HTML. PageRank has a five-page web of its own, small enough to solve by hand.

## Articles

### What a crawler does

- [[what-a-web-crawler-does|What a web crawler does]]: what does a crawler actually do, step by step, and what must it guard against? The crawl loop traced on the toy web with its spider trap, the parts of a URL, and the features a crawler must provide (robustness and politeness) and should provide (quality, scale, efficiency, distribution, freshness, and extensibility).
- [[crawler-politeness|Politeness and robots.txt]]: how does a crawler avoid burdening the sites it visits, and how do sites say what they allow? Rate limits and what they cost a crawler, identifying the crawler, and the Robots Exclusion Protocol as standardized in RFC 9309, with the longest-match rule worked on an example file.

### How a crawler is built

- [[crawler-architecture|Crawler architecture]]: how does the short crawl loop become a program that fetches hundreds of pages a second and stays polite to every host? The modules of a crawler, URL normalization, the URL frontier with its priority and politeness queues traced step by step and in an interactive demo, and a crawl of this site.
- [[near-duplicate-detection|Near-duplicate detection]]: how can a crawler tell that two pages are nearly the same, among billions? Fingerprints, shingling, the Jaccard coefficient, estimating it with MinHash, banding, and simhash, each worked by hand on two sentences.
- [[crawl-freshness|Freshness and recrawling]]: with a fixed budget of fetches, how often should a crawler revisit each page? Page changes as a Poisson process, expected freshness and age derived and checked by simulation, why visiting pages in proportion to their change rate loses to visiting them equally, and the optimal rates found by a Lagrange multiplier.

### The web beyond the crawl

- [[deep-web|The deep web]]: how much of the web can following links never reach, and how can a crawler reach any of it? Content behind logins, forms, and scripts, what the size estimates measured, and the routes in: surfacing forms with the informativeness test, rendering scripts, and sitemaps.
- [[distributed-crawling|Distributed crawling and connectivity servers]]: how is one crawl divided among many machines, and how is the link graph it finds kept small enough to query? Assigning hosts with consistent hashing, exchanging links and fingerprints between nodes, and compressing link lists with locality, gaps, and shared menus.
- [[pagerank|PageRank]]: can the links alone say which pages matter most? The random surfer, the link matrix made stochastic and then given teleportation, the Perron-Frobenius argument for a single answer, power iteration and its convergence rate, the surfer as a Markov chain, personalized PageRank, and HITS, all worked through on a five-page web with an interactive demo.

### In practice

- [[monitoring-websites|Monitoring websites]]: how does a small program watch a few pages for changes without burdening the sites, and how often should it check? Feeds and interfaces first, conditional requests, fingerprints of only the part that matters, and what more frequent checks cost.

## Related topics

- [[search-engine-architecture|Search engine architecture]] places crawling in the full pipeline.
- [[index-construction|Index construction]] covers the distributed indexing that follows a large crawl.
- [[search-at-scale|Search at scale]] discusses how freshness of the index depends on the crawl.
- [[how-web-search-answers-a-query|How web search answers a query]] uses the link analysis and duplicate removal described here.

## Course materials

The course had no programming assignment for this topic. The experiments in these articles crawl a local copy of this site, never an outside server, and are in `tools/experiments/crawling/` in the site repository.

## References

- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapters 19–21. Cambridge University Press.
- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, chapter 3. Addison-Wesley.
- Olston, C., and Najork, M. (2010). Web crawling. *Foundations and Trends in Information Retrieval*, 4(3), 175–246.
