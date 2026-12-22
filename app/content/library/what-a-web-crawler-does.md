---
title: What a Web Crawler Does
summary: Why search engines gather the web by crawling, the parts of a URL, and the crawl loop from seed URLs through fetching and parsing to the frontier, traced on a six-page toy web whose calendar is a spider trap. Breadth-first order and Najork and Wiener's finding that it fetches high-PageRank pages early. The features a crawler must provide (robustness, politeness) and should provide. The bow-tie of Broder and colleagues and the power law of in-degrees, and what they mean for a crawl from given seeds. What links cannot reach, shown by a crawl of this site. Worked problems on the toy crawl and on degree distributions.
tags: information retrieval, web crawling
parent: web-crawling
---

A web crawler loops from seed URLs: take a URL from the frontier, fetch it, and queue the page's new links. A first-in, first-out frontier makes the loop a breadth-first search, which in a crawl of 328 million pages fetched all ten highest-PageRank pages on its first day (Najork and Wiener, 2001). A crawl reaches only pages that some chain of links from its seeds leads to: in AltaVista's 1999 graph of 203 million pages, a page in the core reaches about 100 million (Broder and colleagues, 2000). On a toy web with an endless calendar, a quota of four URLs per host ends the crawl after 10 fetches; a quota of three also loses a real page. Limits: the toy web is constructed; the 1999 figures describe one crawl.

Six ordinary pages sit on two hosts, a university at `uni.edu` and a library at `lib.org`. The university's news page also links to a calendar on a third host, `cal.org`, whose page for each month links to the next month and back to the news page. A crawling program is given one address, the university's home page, and nothing else. It can find only the pages that some chain of links connects to that address. It has to choose an order in which to visit them. And on this small web it never runs out of new addresses, because the calendar has no last month, so it can stop only by deciding to.

A program that does this work is a **web crawler**, also called a spider or robot: it finds and downloads web pages automatically by following the links between them. Olston and Najork (2010, §1, p. 176) list its uses: search engines, web archives, web data mining, and monitoring services that crawl continuously for pages matching their clients' standing queries. For a search engine it is the first stage of [[search-engine-architecture|The Architecture of a Search Engine]]: the crawler gathers pages, an indexer builds an [[inverted-index|inverted index]] from them, and queries are answered from that index. A search engine can return only pages its crawler has fetched, in the form in which it last fetched them. Manning, Raghavan, and Schütze (2008, §20.1) state the objective as "to quickly and efficiently gather as many useful web pages as possible, together with the link structure that interconnects them."

This page assumes the indexing and query processes of [[search-engine-architecture|The Architecture of a Search Engine]]. It is the home of the crawl loop, of the toy web with its calendar, which [[crawler-architecture|Crawler Architecture]] reuses, of the features a crawler must and should provide, and of the web graph's shape as it bears on a crawl. It follows Manning, Raghavan, and Schütze (2008, §19.2.1, §19.5, §§20.1–20.2.1 and §20.2.3) and Olston and Najork (2010, §1, §3.2.1, §4 and §6.2), with Broder and colleagues (2000) for the bow-tie and Najork and Wiener (2001) for breadth-first order. The traces of the toy web and the numbers of the degree distributions are computed by `tools/experiments/crawling/crawl_trace.py` in the site repository, and the crawl of this site by `sitecrawl.py` beside it.

## Why search engines pull pages instead of receiving them

A search engine gathers the web by crawling because the web has no center to ask. Olston and Najork (2010, §1, pp. 176–177) describe it as a federated repository: hundreds of millions of independent content providers held together by shared protocols and formats such as TCP, DNS, HTTP, HTML and the robots exclusion protocol. An aggregator can either pull, fetching pages itself, or try to have providers push their content to it. Harvest, one of the earliest search services, adopted a push model, and in Olston and Najork's account it did not succeed; virtually all aggregators adopted pull instead.

Olston and Najork give reasons. A push protocol would have added to the web's simple set of protocols and raised the cost of becoming a content provider, while pull needs no extra protocol. Pull also lowers the cost of becoming an aggregator, since launching a crawler needs no agreement from anyone, and they report over 1,500 operating crawlers in 2010. And push would need trust between provider and aggregator, which the web at large does not give: the relationship is one of "both mutual dependence and adversarial dynamics" (pp. 177–178).

Pull kept two provisos, which return on this page and its neighbors: the robots exclusion protocol, by which providers exclude part or all of their content from crawling, and the Sitemaps protocol, by which they give hints about their content, its importance and its rate of change (p. 177). Everything else a crawler learns about a site's pages it learns by fetching them.

## What a URL names

A crawler follows links, and each link names a page by its **Uniform Resource Locator** (URL). A URL such as

`https://www.example.edu/graduate/courses.html?term=fall#seminars`

has five parts:

- a **scheme** (`https`), which names the protocol;
- a **host** (`www.example.edu`), which names the server;
- a **path** (`/graduate/courses.html`), which names the resource on that server;
- an optional **query** (`term=fall`), which passes parameters to a program on the server;
- an optional **fragment** (`seminars`), which points to a place within the page and is never sent to the server.

To fetch the page, the crawler resolves the host to an IP address through the Domain Name System (DNS). It then connects to that server and requests the path and query with HTTP.

Many different URLs can name the same page. The host is case-insensitive, the default port can be written or omitted, relative links must be resolved against the page they appear on, and the fragment changes nothing. Reducing URLs to one canonical form, called **URL normalization**, is described in [[crawler-architecture|Crawler Architecture]].

**Example (a changed fragment and a changed query).** The URL above and the same URL ending in `#top` name one page to a crawler, while the same URL with `?term=spring` in place of `?term=fall` may name a different page. The fragment is never sent to the server, so the first two URLs produce the same request. The query is sent, and the server can return different content for each term, so a crawler has to treat the second pair as different URLs unless it knows how the site behaves.

## The crawl loop

Manning, Raghavan, and Schütze (2008, §20.2) give the basic operation of any hypertext crawler, whether for the web, an intranet or another linked collection, and the modules of their reference design (§20.2.1) fill in what happens to each link:

1. **Start from seeds.** The crawl begins with one or more **seed URLs**. Olston and Najork (2010, §4, p. 203) note that the seed set may be chosen by hand or by an algorithm, on criteria such as importance or out-degree; a common, simple choice, in their account, is the root page of a web directory such as OpenDirectory, which links to many important sites.
2. **Choose a URL.** The crawler takes a URL from the **URL frontier**, which "at all times consists of URLs whose corresponding pages have yet to be fetched" (§20.2).
3. **Fetch.** It downloads the page over HTTP.
4. **Parse.** It extracts the page's text, which goes to the indexer, and its links.
5. **Test each link.** The page's content is checked against content already seen at another URL; a URL filter can exclude whole domains; each URL is normalized; and a URL already in the frontier or already fetched is dropped. A surviving URL enters the frontier with a priority (§20.2.1).
6. **Repeat.** In continuous crawling, the URL of a fetched page goes back into the frontier to be fetched again later (§20.2).

The robots.txt test has a place of its own in that design. A URL may wait in the frontier for days or weeks, and the site's robots.txt file can change while it waits, so Manning, Raghavan, and Schütze (2008, §20.2.1) perform the robots check immediately before the fetch, not when the URL is admitted.

It is natural to picture a crawl ending when the frontier is empty and the web has been copied. On the web that point does not come, for two reasons. Some sites generate pages without limit: Olston and Najork (2010, §6.2, p. 226) give the case of calendar tools with a page for every month and a link from each month to the next, "an unbounded chain of dynamically generated pages". And even the highest-throughput crawlers "do not purport to crawl the whole web, or keep up with all the changes" (§1.1, p. 178). A real crawl stops when its budget of time or fetches runs out, or runs continuously; in Manning, Raghavan, and Schütze's design a housekeeping thread decides whether to terminate the crawl (§20.2.1).

### A small crawl, step by step

The toy web shows the loop at a scale where every step can be checked. Leaving out fetching and parsing, which [[crawler-architecture|Crawler Architecture]] describes, the bookkeeping is a queue of URLs to fetch and a set of URLs already seen:

```python
frontier = deque([seed])        # URLs discovered but not yet fetched, first in, first out
seen = {seed}                   # every URL ever added to the frontier
while frontier:
    url = frontier.popleft()
    for link in links_on(url):  # fetch and parse
        if link not in seen and allowed(link):
            seen.add(link)
            frontier.append(link)
```

A URL is marked as seen when it is added to the frontier, not when it is fetched, so a page linked from many places enters the queue only once. Here `allowed` stands for the toy crawler's one rule, a limit on each host.

In the toy web, the university's news page links to the calendar, and the calendar has no last page. The crawler starts from `uni.edu/` and admits at most 4 URLs per host to the frontier, the seed included. In the table, "added" lists the links that entered the frontier; links to URLs already seen are not listed.

| Step | Fetched (depth) | Added to the frontier | Frontier afterward |
|---|---|---|---|
| 1 | `uni.edu/` (0) | `uni.edu/courses`, `uni.edu/news`, `lib.org/` | courses, news, lib.org/ |
| 2 | `uni.edu/courses` (1) | `uni.edu/seminar` | news, lib.org/, seminar |
| 3 | `uni.edu/news` (1) | `cal.org/?m=1` | lib.org/, seminar, m=1 |
| 4 | `lib.org/` (1) | `lib.org/catalog` | seminar, m=1, catalog |
| 5 | `uni.edu/seminar` (2) | none (its one link, to the catalog, is already seen) | m=1, catalog |
| 6 | `cal.org/?m=1` (2) | `cal.org/?m=2` | catalog, m=2 |
| 7 | `lib.org/catalog` (2) | none | m=2 |
| 8 | `cal.org/?m=2` (3) | `cal.org/?m=3` | m=3 |
| 9 | `cal.org/?m=3` (4) | `cal.org/?m=4` | m=4 |
| 10 | `cal.org/?m=4` (5) | none: `cal.org/?m=5` refused, host limit reached | empty |

{{figure: toy-crawl.svg | The toy crawl drawn by depth from the seed. Numbers give the order of fetching, and each arrow is the link through which a page was first discovered. Notice that all six real pages are reached by depth 2; below that the crawl only descends the calendar, one month per level, until the per-host limit refuses cal.org/?m=5.}}

Breadth-first order finished every page at depth 1 before any at depth 2, so the six pages of real content were all fetched within the first seven steps. The calendar, by contrast, contributed a new page at every level. Without the limit the crawl would never end: run without it, the same crawl is still descending the calendar after 12 steps, at depth 7.

The limit stopped the trap, so a stricter limit might seem safer still. It is not.

**Example (a quota of three).** If the crawler admits at most 3 URLs per host instead of 4, the calendar is still cut off, but a real page is lost with it: `uni.edu/seminar`. The university's home, courses and news pages use up `uni.edu`'s quota of three, so the link to `seminar` in step 2 is refused. The crawl ends after 8 fetches, with the calendar stopped at `cal.org/?m=3`. The limit cannot tell a calendar month from a real page; it sees only a count per host. Every defense against traps of this kind trades the pages it saves fetching against the pages it misses. The traces for all three settings are computed by `crawl_trace.py`.

## Breadth-first order and the pages it finds first

A first-in, first-out frontier makes the crawl a breadth-first traversal of the web graph from the seeds, and the order decides which pages a crawl holds when its budget runs out. Najork and Wiener (2001) tested that order at scale. An earlier study by Cho, Garcia-Molina and Page had compared crawl orders on a cached copy of 179,000 pages from `stanford.edu`; in Najork and Wiener's account (§1), ordering the frontier by PageRank worked "extremely well" and breadth-first order almost as well, particularly when good pages were defined by PageRank. Najork and Wiener asked whether breadth-first order still found good pages early on a crawl of the whole web.

Their crawler, Mercator, ran breadth-first with three changes: it downloaded about 500 pages in parallel, opened one connection to a server at a time, and after a download that took $t$ seconds waited $10t$ seconds before contacting that server again (§3). Over 58 days it attempted 532 million downloads, of which 328 million returned valid, unique HTML pages. They then computed [[pagerank|PageRank]] on the crawl's own link graph, scaled so that the average page scores 1 (§4). Pages fetched on the first day averaged 7.04; on the second day, 2.07; after the first week, 1.08; and after the fourth week, 0.59. All of the 10 highest-scoring pages and 91 of the top 100 were fetched on the first day. To check that pages did not score high only because they were fetched early, they recomputed PageRank on the first 28 days alone: 96 percent of the top million pages had been fetched by then, and 76 percent of them were already in that graph's top million (§4).

The cause is the authors' conjecture, not their measurement: "We speculate that breadth-first search is a good crawling strategy because the most important pages have many links to them from numerous hosts, and those links will be found early, regardless of on which host or page the crawl originates" (§5). They also argue that ordering by PageRank, though it steers a crawl toward better pages, was too costly to recompute as a crawl grows: computing PageRank for their 351 million URLs took over a day (§5). Olston and Najork's (2010, §4.1, p. 206) summary of three studies scopes the result: starting from high-PageRank seeds, breadth-first crawling does well early in a crawl but not as well as the other orders later.

Breadth-first order is therefore a baseline, not the end point. In the design of Manning, Raghavan, and Schütze (2008, §20.2.3), each URL entering the frontier gets a priority that depends on both the page's quality and how often it changes; [[crawler-architecture|Crawler Architecture]] builds that frontier.

## Features a crawler must provide

Manning, Raghavan, and Schütze (2008, §20.1.1) name two features that any crawler on the open web must have: robustness against the web, and politeness toward it. The toy web's endless calendar is a case of the first.

### Robustness

A **spider trap** is a server that generates web pages without limit and so can hold a crawler fetching pages in one domain forever. Manning, Raghavan, and Schütze (2008, §20.1.1) require crawlers to be resilient to such traps and note that not all are malicious: "some are the inadvertent side-effect of faulty website development." Three kinds show the range:

- A calendar with a link from each month to the next has no last page (Olston and Najork, 2010, §6.2, p. 226).
- A server can answer any path with a valid page: Manning, Raghavan, and Schütze (2008, §19.5) give `http://www.yahoo.com/any_string`, which returned a page rather than an error, a "soft 404". If such a page carries a relative link such as `a/`, the link resolves to a new path on every fetch, `/a/`, `/a/a/`, `/a/a/a/` and so on (the site's own construction).
- Deliberate traps are set up by spammers to inject large amounts of their content into a search engine's index, in the hope of ranking high or of supplying links that bias link-based ranking such as PageRank (Olston and Najork, 2010, §6.2, pp. 226–227).

Olston and Najork (2010, §6.2, p. 227) report that "not much research has been published on algorithms or heuristics for detecting crawler traps directly." The defenses on record are budgets and tests rather than detectors. The IRLbot crawler gives each site a budget and orders a site's URLs by the budget left and the domain's reputation (§6.2); the toy crawler's quota is a cruder budget of the same kind. The content test of step 5 recognizes a page already seen at another URL, and URL normalization recognizes trivially different URLs as one (Manning, Raghavan, and Schütze, 2008, §20.2.1). A limit on path depth or URL length would stop the `/a/a/a/` chain, at the cost of any real page deeper than the limit. AltaVista's crawl, the one Broder and colleagues measured, ran under rules to avoid overloading servers, to avoid "robot traps (artificial infinite paths)", to detect spam, and to deal with connection time-outs (Broder and colleagues, 2000, §2.1).

Robustness also covers responses that are slow, broken or mislabeled; [[document-delineation|From Bytes to Documents]] treats turning such responses into text.

### Politeness

Robustness protects the crawler from the web; politeness protects the web from the crawler. Web servers have "both implicit and explicit policies regulating the rate at which a crawler can visit them", and a crawler must respect them (Manning, Raghavan, and Schütze, 2008, §20.1.1). The explicit policies are published in robots.txt; for any crawler built outside a professional team, Manning, Raghavan, and Schütze (§20.2) ask for one connection to a host at a time and a wait of a few seconds between requests to it. Without safety mechanisms, Olston and Najork (2010, §1.1, p. 178) write, a high-throughput crawler "can inadvertently carry out a denial-of-service attack". Najork and Wiener (2001, §3) report that Mercator's wait of ten times the last download's duration, which they did not strictly need, reduced the complaints they received. [[crawler-politeness|Politeness and robots.txt]] gives the rules and how robots.txt is read.

## Features a crawler should provide

A crawler with only robustness and politeness would be safe but not necessarily useful. Manning, Raghavan, and Schütze (2008, §20.1.2) list six features a crawler should also provide:

- **Distributed.** It should be able to run on several machines. Their reference point is that fetching a billion pages (a small fraction of the static web in 2008, by their account) in a month-long crawl takes several hundred pages each second (§20.2); [[distributed-crawling|Distributed Crawling and Connectivity Servers]] divides that work.
- **Scalable.** Adding machines and bandwidth should raise the crawl rate.
- **Performance and efficiency.** It should make efficient use of processors, storage and network bandwidth. Waiting on one server at a time wastes most of the network: Mercator's 500 parallel downloads gave about 10 million pages a day, where one at a time would have given well under 100,000 (Najork and Wiener, 2001, §3).
- **Quality.** Since "a significant fraction of all web pages are of poor utility for serving user query needs," it should be biased toward fetching useful pages first.
- **Freshness.** In many applications it should crawl continuously, refetching each page at a rate that approximates the page's rate of change; [[crawl-freshness|Freshness and Recrawling]] works out the rates.
- **Extensible.** New data formats and fetch protocols keep appearing, so the architecture should be modular.

## The bow-tie: what a crawl from given seeds can reach

The toy crawl reached every page because every page could be reached from its seed. Whether that holds on the web depends on the shape of the link graph. The **web graph** has one node for each page and one directed edge for each link. The links into a page are its **in-links** and their number is its **in-degree**; the links out of it are its **out-links**, and their number its **out-degree**. Manning, Raghavan, and Schütze (2008, §19.2.1) note that the graph is not strongly connected: there are pairs of pages such that no chain of links leads from one to the other. A directed graph is **strongly connected** when every node can reach every other along its edges.

Broder and colleagues (2000) worked out what the web looks like instead, from an AltaVista crawl of May 1999 with 203 million URLs and 1,466 million links (§2.1). Their evidence was a set of breadth-first searches. From each of 570 randomly chosen pages they ran one search following links forward and one following them backward. Every search behaved in one of two ways: it died out after a small set of pages (fewer than 90 in 90 percent of those cases, a few hundred thousand at most), or it "exploded" to about 100 million pages, but never to the 186 million pages of the largest weakly connected component, the pages joined when links are followed in either direction (§2.2.4). Start pages that exploded both ways were in one strongly connected component; every start page in it reached exactly 99,630,178 pages forward and 99,807,161 backward (§3). From those counts and the size of the component, they solved for the rest. The result is the **bow-tie** (§§1.1, 3):

- a **strongly connected core** (SCC) of about 56 million pages, 28 percent of the crawl, in which every page can reach every other;
- a set **IN** of about 43 million pages that can reach the core but cannot be reached from it, "possibly new sites that people have not yet discovered and linked to";
- a set **OUT** of about 43 million pages that can be reached from the core but do not link back to it, "such as corporate Websites that contain only internal links";
- about 44 million pages in **tendrils**, connected to IN or OUT without passing through the core, and about 17 million in pieces disconnected from the rest.

The consequences for a crawl follow from the definitions. A crawl seeded inside the core reaches the core and OUT, about 100 million of the 203 million pages, and nothing in IN, the tendrils or the disconnected pieces, however long it runs. Pages in IN are found only from a seed in IN or upstream of it. Olston and Najork (2010, §3.2.1, p. 198) draw two implications: seeds "should be selected carefully, and multiple seeds may be necessary to ensure good coverage", and a crawl to a fixed depth such as 20 links cannot be assured of covering the graph, because some pages are hundreds of links away. Broder and colleagues found the directed diameter of the core to be at least 28 and the longest finite shortest path to be at least 503 links (§3.5). A limit on crawl depth, counted in links from the seeds, therefore has a price on the real web that it lacks on the toy web, where every real page lies within two links of the seed. (It differs from a limit on the depth of a URL's path, which counts directory levels within one address.)

Broder and colleagues (2000, §3.4) also estimate, from the region sizes, that a path exists between a randomly chosen ordered pair of pages only 24 percent of the time: a path is likely only if the first page lies in the core or IN (about 49 percent of pages) and the second in the core or OUT (also about 49 percent; the percentages are the site's arithmetic from their counts). Two conditions limit all of these numbers. Olston and Najork (2010, §3.2, p. 197) warn that the structural findings come from data sets of very different size, date and method, so "caution is warranted in their interpretation." And the graph Broder and colleagues measured was itself a crawl: AltaVista's crawler began from "a large set of starting points accumulated over time from various sources, including voluntary submissions" and proceeded "in roughly a BFS manner" (§2.1). No link in their graph leads from the core or OUT into IN, so a link-follower seeded only in the core would not have found those pages; the crawl that holds them must have entered IN from a starting point there, or through links no longer in the graph (the site's inference from the definitions).

**Example (the bow-tie of the toy web).** The toy web has a core, an OUT set and no IN set. The university's home, courses and news pages, the library's home page and every calendar page can all reach one another, because each calendar page links back to the news page. They form the core. The pages `uni.edu/seminar` and `lib.org/catalog` are in OUT: the core reaches them, and from them the only link leads from `seminar` to the catalog, which has no links at all. With the calendar cut at its fourth month the graph has 10 pages. The 8 core pages each reach all 9 others, `seminar` reaches 1 page and the catalog reaches none, so $8 \times 9 + 1 = 73$ of the $10 \times 9 = 90$ ordered pairs of distinct pages are joined by a path. A crawl seeded at the catalog fetches one page and stops.

## In-degrees follow a power law

If every page chose the destinations of its links uniformly at random, in-degrees would follow the [[poisson-distribution|Poisson distribution]], bunched around their mean (Manning, Raghavan, and Schütze, 2008, §19.2.1). They do not. The number of pages with in-degree $i$ is close to proportional to $1/i^{\gamma}$, a **power law**. Broder and colleagues (2000, §2.2.1) measured $\gamma \approx 2.1$ for in-degree, the same in their May and October 1999 crawls and in agreement with earlier studies, and $2.72$ for out-degree, though "the initial segment of the out-degree distribution deviates significantly from the power law". Manning, Raghavan, and Schütze (2008, §19.2.1) give 2.1 as the value studies typically report, put the average in-degree at roughly 8 to 15 across a range of studies, and point out that [[term-statistics|Zipf's law]] for words is also a power law, with exponent 1.

What the exponent 2.1 implies can be computed. Take the law to hold for every page with at least one in-link (it cannot cover pages with none, since $1/0^{2.1}$ is undefined), and write the share of pages with in-degree $i$ as $P(i) = c/i^{2.1}$. The shares must sum to 1:

$$1 = \sum_{i=1}^{\infty} \frac{c}{i^{2.1}} = c\,\zeta(2.1), \qquad \zeta(s) = \sum_{i=1}^{\infty} \frac{1}{i^{s}},$$

where $\zeta$ is the Riemann zeta function, the name for this sum. It has no closed form at 2.1. Summing the series numerically gives $\zeta(2.1) = 1.5602$, so $c = 1/1.5602 = 0.641$, and that is also $P(1)$: almost two pages in three have a single in-link. The next share is $P(2) = 0.641 / 2^{2.1} = 0.641/4.287 = 0.150$. The average in-degree is

$$\sum_{i=1}^{\infty} i \cdot \frac{c}{i^{2.1}} = c \sum_{i=1}^{\infty} \frac{1}{i^{1.1}} = \frac{\zeta(1.1)}{\zeta(2.1)} = \frac{10.5844}{1.5602} = 6.78,$$

more than six times the most common value. The series for $\zeta(1.1)$ converges very slowly, because its terms shrink only as $1/i^{1.1}$: the rare pages with large in-degree carry a large share of the links. Under this law the pages with more than 100 in-links, about 0.4 percent of all pages, receive 60 percent of the links. The share at in-degree 1 settles quickly as the largest in-degree grows: it is 1 if no page has more than one in-link, 0.811 with a largest in-degree of 2, 0.670 with 10, 0.643 with 100 and 0.641 with 10,000. The script computes and checks each of these numbers.

The skew is consistent with Najork and Wiener's speculation that important pages are found early because many pages link to them, though neither they nor Broder and colleagues test the connection. On this reading, which is the site's, a page with hundreds of in-links enters the frontier as soon as any one of hundreds of pages is fetched, while a page with one in-link waits for that one page.

## What no crawl of links can reach

Even a robust, polite crawler with unlimited time would not fetch the whole web. Following links reaches only pages that some reachable page links to, which leaves out IN, the tendrils and the disconnected pieces of the bow-tie when the seeds lie in the core. Some content has no link leading to it at all: content reachable only by filling in HTML forms "cannot be reached via conventional crawlers that just follow hyperlinks" (Olston and Najork, 2010, §7, p. 230). [[deep-web|The Deep Web]] treats that content, with pages behind logins and pages built by scripts, what the estimates of its size measured, and the routes by which crawlers reach some of it, sitemaps among them.

**Example (a crawl of this site).** On 21 December 2026, `sitecrawl.py` crawled a local copy of this site, at commit `a436370c`, when the site had 895 library pages. It ran breadth-first from the home page, followed links on the same host only, and waited 0.1 s between requests. It fetched 900 pages in under two minutes: the 895 library pages and five others (the home page, Library, Stats, Contact and Privacy). The site is shallow: by depth the pages numbered 1, 5, 62, 616 and 216 at depths 0 to 4, so no page lay more than four links from the home page. Two kinds of page were missing. The crawl never requested `/sitemap.xml` or `/llms.txt`, though both exist, because no link on any of the 900 pages leads to them; this site announces its sitemap in the `Sitemap:` line of its robots.txt, which this crawler read only for its rules. And it fetched no page of the bibliography, which the Stats page and every References entry link to (the crawler refused 3,220 URLs by robots.txt): the site's robots.txt at that commit disallowed `/bibliography?` (the bibliography filtered and paged), and the robots parser in Python's standard library (version 3.11.0) read that rule as `/bibliography`, which excluded every bibliography page. What a crawl holds depended on its rules as well as on the links.

## Terms used on this page

- **Web crawler.** A program that finds and downloads web pages by following the links between them; also called a spider or robot.
- **Seed URLs.** The URLs a crawl starts from.
- **URL frontier.** The URLs discovered but not yet fetched.
- **URL normalization.** Reducing the different URLs of one page to one canonical form.
- **Spider trap.** A server or site that generates pages without limit.
- **Politeness.** Respecting a server's explicit and implicit policies on how often a crawler may visit.
- **Web graph.** The directed graph with a node for each page and an edge for each link.
- **In-degree, out-degree.** The number of links into and out of a page.
- **Strongly connected component (SCC).** A maximal set of nodes each of which can reach every other along directed edges; the core of the bow-tie.
- **IN, OUT, tendrils.** Pages that can reach the core but not be reached from it; pages reached from the core that cannot reach it; pages connected to IN or OUT without passing through the core.
- **Power law.** A distribution in which the number of items with value $i$ is proportional to $1/i^{\gamma}$ for some exponent $\gamma$.

## Worked problems

Problem 1 is posed on the toy web of this page. Problems 2 to 4 are adapted from Manning, Raghavan, and Schütze (2008), Exercises 19.1 to 19.4 and 21.1, restated in our own words; Problems 2 and 3 use the out-degree exponent 2.72 that Broder and colleagues measured in place of the exercises' 2.1, and Problem 4 uses a new average. The script `crawl_trace.py` computes the numbers.

**Problem 1 (a different seed).** Run the toy crawl again, breadth-first with at most 4 URLs per host, from the seed `lib.org/` instead of `uni.edu/`. Give the trace, and say what changes.

The library's home page links to its catalog and to the university's home page, so both enter the frontier at depth 1. The rest follows the loop, one fetch per row. As before, links to URLs already seen are not listed.

| Step | Fetched (depth) | Added to the frontier |
|---|---|---|
| 1 | `lib.org/` (0) | `lib.org/catalog`, `uni.edu/` |
| 2 | `lib.org/catalog` (1) | none (it has no links) |
| 3 | `uni.edu/` (1) | `uni.edu/courses`, `uni.edu/news` |
| 4 | `uni.edu/courses` (2) | `uni.edu/seminar` |
| 5 | `uni.edu/news` (2) | `cal.org/?m=1` |
| 6 | `uni.edu/seminar` (3) | none (the catalog is already seen) |
| 7 | `cal.org/?m=1` (3) | `cal.org/?m=2` |
| 8 | `cal.org/?m=2` (4) | `cal.org/?m=3` |
| 9 | `cal.org/?m=3` (5) | `cal.org/?m=4` |
| 10 | `cal.org/?m=4` (6) | none: `cal.org/?m=5` refused, host limit reached |

The crawl again makes 10 fetches and reaches the same 10 pages, because the library's home page lies in the core of the toy web, the core reaches every page, and the quota again stops the calendar at its fourth month (the core itself is unbounded). What changes is the order and the depths. The six real pages are now all fetched within the first six steps, one step sooner than from the university, since the catalog comes early. Every university page is one level deeper than before, and the calendar ends at depth 6 where it ended at depth 5. Depth measures distance from the seed, so it is a property of the crawl and not of the page.

**Problem 2 (adapted from Exercises 19.1 and 19.2).** Suppose the number of pages with out-degree $j$ is proportional to $1/j^{2.72}$ for $j = 1, 2, 3, \dots$ What fraction of pages has out-degree 1, and what is the average out-degree?

The method is the one used in the section on in-degrees, with a different exponent. Write $P(j) = c/j^{2.72}$. The shares sum to 1, so $c\,\zeta(2.72) = 1$. Summing numerically, $\zeta(2.72) = 1.2685$, so $c = 1/1.2685 = 0.788$: under this law 78.8 percent of pages with any out-link have exactly one. The next share is $P(2) = 0.788/2^{2.72} = 0.788/6.589 = 0.120$. The average out-degree is

$$\sum_{j=1}^{\infty} j \cdot \frac{c}{j^{2.72}} = \frac{\zeta(1.72)}{\zeta(2.72)} = \frac{2.0159}{1.2685} = 1.59.$$

The steeper exponent puts more of the pages at degree 1 than the in-degree law does (0.788 against 0.641) and gives a much smaller mean (1.59 against 6.78), because the terms $1/j^{1.72}$ of the mean's series shrink fast enough that large degrees carry little weight. The numbers describe the fitted law, not the 1999 crawl: Broder and colleagues report that the out-degree distribution departs from the law at its low end, which is where these shares lie.

**Problem 3 (adapted from Exercise 19.3).** With the same law, what happens to the fraction of pages with out-degree $j$ as the largest out-degree in the graph grows without bound? How does the answer depend on the exponent?

If the largest out-degree is $M$, the normalizing sum stops at $M$, and the fraction of pages with out-degree $j \le M$ is

$$P_M(j) = \frac{1/j^{2.72}}{\sum_{k=1}^{M} 1/k^{2.72}}.$$

The denominator grows with $M$, so every fraction diminishes as $M$ grows. It does not diminish to zero: the denominator converges to $\zeta(2.72)$, so $P_M(j)$ falls to the limit $1/(j^{2.72}\,\zeta(2.72))$ of Problem 2. For out-degree 1 the fraction is 1 when $M = 1$, then $0.868$ for $M = 2$, $0.795$ for $M = 10$, and $0.788$ for $M = 100$ and for $M = 10{,}000$.

The same holds for every exponent above 1, since $\sum 1/k^{s}$ converges exactly when $s > 1$; the larger the exponent, the sooner the fraction settles. At $M = 10$ the fraction for exponent 2.72 is within 1 percent of its limit, where the fraction for exponent 2.1 (0.670 against 0.641) is still about 5 percent above its own. For an exponent of 1 or less the sum grows without bound, so every fraction diminishes to zero and no limiting distribution exists.

**Problem 4 (adapted from Exercises 19.4 and 21.1).** (a) The average in-degree of the pages in a snapshot of the web graph is 12. What is the average out-degree? (b) Is it always possible to follow links from any page of the web graph to any other?

(a) It is also 12, provided both ends of every counted link lie in the snapshot. Each link is one out-link of the page it leaves and one in-link of the page it enters. Summing in-degrees over all pages counts every link once, and so does summing out-degrees. The two sums are equal, and dividing each by the same number of pages gives equal averages. The distributions can still differ, and Broder and colleagues measured different exponents for the two.

The identity also tests the fitted laws. The in-degree law gives a mean of 6.78 over pages with at least one in-link, and the out-degree law of Problem 2 a mean of 1.59 over pages with at least one out-link. If both held exactly in one graph, the share $a$ of pages with an in-link and the share $b$ with an out-link would have to satisfy $6.784\,a = 1.589\,b$ (the two means to three decimals), so $a = 0.234\,b$ and $a$ could be at most $0.234$: at least 76.6 percent of pages would have no in-link at all. Read alongside Broder and colleagues' remark about the low end of the out-degree distribution, this says that the fitted laws describe the shape of each distribution, not every degree in it; the arithmetic is the site's.

(b) No. The web graph is not strongly connected. In the bow-tie, no page of the core can reach a page of IN, and no page of OUT can reach the core, and Broder and colleagues estimate that a directed path exists for only 24 percent of random ordered pairs. The toy web shows it on a small scale: no link leaves `lib.org/catalog`, so no other page can be reached from it.

## A crawl holds what its seeds and rules reach

A crawler is a loop over a frontier, and nothing in the loop knows the web as a whole: it knows only the links of the pages it has fetched and the rules it was given. On the toy web, seeds at the university's and the library's home pages reached the same ten pages and only the order and depths changed; a seed at the fourth calendar month would reach other months, because the quota counts from wherever the crawl enters a host; and a seed at the catalog reached one page; a quota of four stopped the calendar, and a quota of three cost a real page. On the 1999 web, a seed in the core reached about 100 million of 203 million pages, and the graph that showed this was itself the reach of a crawl with many seeds and rules against traps. On this site, every library page was within four links of the home page, while the sitemap, linked from nowhere, and the bibliography, excluded by one reading of robots.txt, stayed out. Change the seeds to another part of the link graph, or change the rules, and the collection changes; the order of the frontier then decides which part of it arrives first.

The toy crawler fetched as fast as it liked. [[crawler-politeness|Politeness and robots.txt]] establishes how fast a real one may fetch from one server and how a site says which pages may be fetched at all. [[crawler-architecture|Crawler Architecture]] turns the loop into a program that fetches hundreds of pages a second, with URL normalization and a frontier that orders by priority while staying polite. [[near-duplicate-detection|Near-Duplicate Detection]] gives the content test that keeps copies from multiplying, [[crawl-freshness|Freshness and Recrawling]] the rates at which to revisit pages, and [[deep-web|The Deep Web]] the content no link leads to.

## References

- Broder, A., Kumar, R., Maghoul, F., Raghavan, P., Rajagopalan, S., Stata, R., Tomkins, A., and Wiener, J. (2000). Graph structure in the web. *Computer Networks*, 33(1–6), 309–320.
- Cho, J., Garcia-Molina, H., and Page, L. (1998). Efficient crawling through URL ordering. In *Proceedings of the Seventh International World Wide Web Conference*, 161–172. Cited from Najork and Wiener (2001).
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 19.2.1, 19.5, 20.1–20.2.1 and 20.2.3, and Exercises 19.1–19.4 and 21.1. Cambridge University Press. Online edition (2009); exercise numbers follow it.
- Najork, M., and Wiener, J. L. (2001). Breadth-first search crawling yields high-quality pages. In *Proceedings of the Tenth International World Wide Web Conference (WWW10)*, 114–118. HTML version of the proceedings; locations are its section numbers.
- Olston, C., and Najork, M. (2010). Web crawling. *Foundations and Trends in Information Retrieval*, 4(3), 175–246.
