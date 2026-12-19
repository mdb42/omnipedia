---
title: Crawler Architecture
summary: The modules of a web crawler and how URLs flow between them. Fetching and DNS resolution, parsing, URL normalization, filtering and duplicate URL elimination, the content-seen test, and the URL frontier with its priority and politeness queues, illustrated by a crawl of this site. How priorities are chosen: crawl ordering by links seen so far, and focused crawling. Worked problems on normalization, fingerprint collisions and the frontier trace.
tags: information retrieval, web crawling, architecture
parent: web-crawling
---

A production web crawler divides the crawl loop into modules: a URL frontier, DNS resolution, fetching, parsing, a content-seen test by fingerprint, a URL filter and duplicate URL elimination. The two per-link tests must be fastest, since most links lead somewhere already seen: 1,501 of 1,640 in a crawl of this site. Mercator's frontier separates priority from politeness: front queues order URLs by priority, and per-host back queues, scheduled by a heap of due times, decide when each host is contacted. In a nine-URL trace on four hosts the thread was busy 39 percent of 6.2 seconds; more hosts, not more back queues, would cut the idle time. Priorities come from ordering policies such as backlink counts, PageRank on the crawl so far, or a focused crawler's classifier.

The toy crawler of [[what-a-web-crawler-does|what a web crawler does]] needed a queue, a set and a few lines of Python. Its crawl loop is short: take a URL, fetch it, extract links, add them to the list. Now the crawler must run for months, fetch hundreds of pages a second, and wait out every host's delay from [[crawler-politeness|politeness and robots.txt]]. What parts does it need, and how does it decide which URL to fetch next?

The answer is to divide the loop into modules, each solving one problem, and to give one of them, the URL frontier, the job of choosing the next URL. This article follows the architecture in Manning, Raghavan, and Schütze (2008, §20.2). It is based on the Mercator crawler (Heydon and Najork, 1999; Najork and Heydon, 2002). Olston and Najork (2010) survey the field more broadly.

Here is the route. First we name the modules and follow one link through all of them. Then we look at each module in turn: DNS resolution, fetching and parsing, the test for content already seen, URL normalization, and the filters that decide which links survive. Next comes the URL frontier, the part that orders the crawl, traced step by step on nine URLs from four hosts, and the policies that set a URL's priority: crawl ordering and focused crawling. Then a crawl of this site shows the same steps on real pages. Worked problems close the article.

## The modules

A URL passes through these stages:

1. **URL frontier.** Holds the URLs waiting to be fetched and decides which comes next.
2. **DNS resolution.** Converts the URL's host name to an IP address.
3. **Fetch.** Downloads the page with HTTP.
4. **Parse.** Extracts the text and the links.
5. **Content seen?** Checks whether this content has already been fetched under another URL.
6. **URL filter.** Applies robots.txt and other rules to each extracted link.
7. **Duplicate URL elimination.** Drops links already in the frontier or already fetched.

Links that survive enter the frontier, and the cycle repeats. Many threads run it at once, so that while one waits on a slow server, others are fetching.

{{figure: crawler-modules.svg | The modules of a crawler. A URL leaves the frontier, is resolved, fetched and parsed; the page's text goes to the indexer, and its links pass three tests before re-entering the frontier as new URLs. Notice that each test consults its own store (dashed): fingerprints of documents already fetched, cached robots.txt rules, and the set of URLs already seen.}}

**Example (which tests must be fastest).** Of the three tests, the URL filter and duplicate URL elimination have to be the fastest. The content test runs once per page, but the other two run once per link, and a page has dozens of links. Most of those links lead somewhere the crawler has already been. In the crawl of this site described below, 1,501 of the 1,640 links found, more than nine in ten, were to URLs already seen. Duplicate elimination discards most links, and only a small fraction ever reach the frontier.

### One link, followed through the modules

The modules are easier to understand on a single link than in the abstract.

Suppose the crawler fetches `http://Example.COM:80/a/b.html` and the parser finds the link `../c.html#sec2` in it.

1. **Normalization.** Resolved against the page, the link becomes `http://Example.COM:80/c.html#sec2`. Lowercasing the host, dropping the default port and dropping the fragment give `http://example.com/c.html`, as the first row of the table under URL normalization below shows.
2. **URL filter.** The crawler looks up `example.com` in its robots.txt cache. If the cached rules disallow `/c.html`, the link is dropped here.
3. **Duplicate URL elimination.** The crawler computes a fingerprint of the normalized URL and looks it up in the set of URLs seen. If another page linked to the same URL earlier, the link is dropped.
4. **Frontier.** Otherwise the URL is added to the seen set and to the frontier, with a priority.
5. **Later, at fetch time.** When the frontier releases the URL, the crawler resolves `example.com`. It probably finds the address in its DNS cache, since it fetched from that host recently. It checks robots.txt again and fetches the page. If the page's content fingerprint matches one already stored, the page is not indexed and its links are not followed.

Each step in that walk is a module with its own problem. The sections below take them in the order a URL meets them at fetch time.

### DNS resolution

Every new host requires a DNS lookup, which can take a second or more. The standard lookup functions in many libraries also block the thread that calls them. At hundreds of fetches a second, DNS becomes a bottleneck. Large crawlers therefore run their own asynchronous resolvers and keep a cache of recent results, since links in a page usually point to hosts seen recently (Manning, Raghavan, and Schütze, 2008, §20.2.2).

### Fetching and parsing

The fetcher sends an HTTP request and handles what comes back: redirects, errors, timeouts, and responses of the wrong type. It should check the `Content-Type` header, and the size, before reading a whole response. The crawl of this site below shows what skipping that check costs. The parser then extracts the text for the indexer and the targets of the page's links. HTML found on the web is often malformed, so parsers must be forgiving.

### Content seen?

Much of the web is copied. If a page's content has been fetched before under another URL, there is no point indexing it again or following its links. The crawler computes a **fingerprint** of each page's content, such as a 64-bit hash, and checks it against those of pages already fetched. Exact fingerprints catch only identical copies. [[near-duplicate-detection|Near-duplicate detection]] covers shingling, which also catches copies that differ slightly.

### URL normalization

The content test catches copies after they are fetched. Normalization tries to avoid fetching them at all. Before a link can be checked for duplicates, it must be reduced to a canonical form, since many strings name the same page. The safe steps follow from the URL standard:

- resolve relative links against the URL of the page they appear on;
- lowercase the scheme and host, which are case-insensitive;
- remove the port when it is the default for the scheme (80 for `http`, 443 for `https`);
- remove the fragment, which is never sent to the server;
- give an empty path the value `/`.

| Link found | On page | Normalized |
|---|---|---|
| `../c.html#sec2` | `http://Example.COM:80/a/b.html` | `http://example.com/c.html` |
| `HTTPS://EXAMPLE.com:443/a/?q=1` | any | `https://example.com/a/?q=1` |
| `mailto:x@example.com` | any | not a web page; discarded |

Further steps are tempting but depend on the site. Removing a trailing slash, sorting query parameters, dropping session identifiers, or ignoring the case of the path can merge URLs that a particular server treats differently. The path is the server's business, and only the server knows which spellings it treats alike. Many pages also declare a preferred URL for themselves with a `<link rel="canonical">` element, which a crawler can use as a hint.

### URL filter and duplicate elimination

The **URL filter** discards links the crawler should not fetch. Some are disallowed by the host's robots.txt, which the filter caches for each host. Others are excluded by the crawler's own rules, such as other domains in a crawl restricted to one site, file types it cannot use, or URLs that are suspiciously long or deep. A URL may wait in the frontier for days while the host's robots.txt changes. Manning, Raghavan, and Schütze (2008, §20.2.1) therefore repeat the robots.txt check immediately before the fetch.

**Duplicate URL elimination** then checks each surviving link against the set of URLs already seen. On a large crawl this set holds billions of URLs. It is stored as fingerprints of URLs, sorted and kept largely on disk, with a cache in memory (Heydon and Najork, 1999, §3.8).

The arithmetic shows why fingerprints are used. Ten billion URLs averaging 80 characters would take $10^{10} \times 80$ bytes, or 800 gigabytes, as strings. As 64-bit fingerprints they take $10^{10} \times 8$ bytes, or 80 gigabytes, a tenth of the size. The price of a fingerprint is a small chance that two different URLs share one, so that the second is wrongly taken as seen. Problem 3 below computes that chance.

## The URL frontier

Every module so far handles one URL at a time. The frontier is where the crawler decides which URL comes next, and it has two competing jobs:

- It should fetch important pages first and revisit pages that change often.
- It must never send two requests to the same host at once, and must wait between requests to a host.

A single queue does both badly. Links have locality: many of the links on a page point to other pages on the same host (Manning, Raghavan, and Schütze, 2008, §20.2.3). A queue in priority or discovery order therefore holds runs of URLs from one host, which politeness forbids fetching back to back. Mercator's frontier separates the two jobs into two sets of queues (Najork and Heydon, 2002; Manning, Raghavan, and Schütze, 2008, §20.2.3).

- **Front queues handle priority.** Each new URL is given a priority from 1 to $F$, based on signals such as its estimated quality or how often its page has changed. It is placed in the front queue for that priority. When a back queue needs refilling, a selector picks a front queue, favoring the high-priority ones but taking from all of them. The course text leaves the selector's policy open, saying only that the choice is biased toward queues of higher priority, usually by a random process. How the priority itself is chosen is the subject of [Choosing the order](#choosing-the-order) below.
- **Back queues handle politeness.** Each back queue holds URLs from a single host, and a table records which host each queue serves. URLs taken from the front queues are routed to the back queue of their host. When a back queue empties, it is assigned a new host.
- **A heap schedules the hosts.** Each back queue has an entry in a heap, keyed by the earliest time its host may be contacted again. A thread takes the back queue at the top of the heap and waits if that time has not yet arrived. It fetches one URL and puts the queue back with a new time, set by the delay rules of [[crawler-politeness|politeness]].

With this design, priority decides which URLs reach the back queues and politeness decides when each host is visited. Mercator's designers recommend, as a rough rule, about three times as many back queues as crawler threads (Manning, Raghavan, and Schütze, 2008, §20.2.3), so that threads rarely wait for a host to become available.

### A frontier traced step by step

The rules are easier to follow on a small example, with every time computed. The frontier below has two front queues, three back queues, and one crawler thread. Nine URLs on four hosts have arrived with priorities:

- high priority, in front queue 1: `a.com/1`, `b.org/1`, `a.com/2`, `c.net/1` and `a.com/3`;
- low priority, in front queue 2: `d.edu/1`, `b.org/2`, `c.net/2` and `d.edu/2`.

The real selector chooses at random with a bias toward high priority. To make the trace repeatable, this one takes from the front queues in the fixed pattern 1, 1, 2, 1, 1, 2, and so on, skipping a queue that is empty. Each host answers in a fixed time: 0.2 seconds for `a.com`, 0.5 for `b.org`, 0.1 for `c.net` and 0.3 for `d.edu`. After each fetch the host may not be contacted again for 10 times that long, the rule from [[crawler-politeness|politeness]].

At the start, each empty back queue is filled. Back queue 1 takes the first URL selected, `a.com/1`, and is assigned the host `a.com`. Back queue 2 takes `b.org/1`. The third selection comes from front queue 2, `d.edu/1`, and back queue 3 is assigned `d.edu`. All three are available at time 0.

{{figure: mercator-frontier.svg | The example frontier at time 0. Front queues order URLs by priority; the router sends each URL to the back queue of its host; the heap holds the earliest time each back queue's host may be contacted. Notice that the thread never looks at the front queues directly: it always serves the back queue at the top of the heap.}}

The thread then repeats four steps:

1. Take the back queue with the earliest time from the heap, the lower queue number on a tie.
2. Wait for that time if necessary.
3. Fetch one URL.
4. Put the queue back with its next allowed time.

When a queue empties, it is refilled from the front queues. A URL for a host that already has a back queue is appended to that queue, and the first URL for a new host claims the empty queue. A refilled queue for a host fetched before must still wait out that host's delay.

| Step | Fetch (s) | Queue | URL | Host's next contact (s) |
|---|---|---|---|---|
| 1 | 0.0–0.2 | 1 | `a.com/1` | 2.2 |
| 2 | 0.2–0.7 | 2 | `b.org/1` | 5.7 |
| 3 | 0.7–1.0 | 3 | `d.edu/1` | 4.0 |
| 4 | 1.0–1.1 | 2 | `c.net/1` | 2.1 |
| 5 | 2.1–2.2 | 2 | `c.net/2` | 3.2 |
| 6 | 2.2–2.4 | 1 | `a.com/2` | 4.4 |
| 7 | 4.0–4.3 | 2 | `d.edu/2` | 7.3 |
| 8 | 4.4–4.6 | 1 | `a.com/3` | 6.6 |
| 9 | 5.7–6.2 | 3 | `b.org/2` | 11.2 |

Between the fetches, the queues are refilled as follows:

- **Step 1.** Queue 1 empties and takes `a.com/2`, so it keeps `a.com`; it is due at 2.2, not at once, because `a.com` was just fetched.
- **Step 2.** Queue 2 empties and is assigned `c.net`, with `c.net/1`.
- **Step 3.** Queue 3 empties and is assigned `b.org`, with `b.org/2`; it is due at 5.7.
- **Step 4.** Queue 2 empties. The selector first draws `a.com/3`, which joins queue 1 because `a.com` already has a queue, then `c.net/2`, which goes back into queue 2, due at 2.1.
- **Step 5.** Before it, the thread is idle from 1.1 to 2.1: no host is due. Afterward, queue 2 is assigned `d.edu` with `d.edu/2`, due at 4.0, and the front queues are empty.
- **Steps 6 to 9.** No more refills are possible. The thread is idle from 2.4 to 4.0, from 4.3 to 4.4, and from 4.6 to 5.7, waiting for the next host to come due.

What does the trace show? Every host is contacted exactly when its delay allows and never sooner: `a.com` at 0.0, 2.2 and 4.4, two seconds after each 0.2-second fetch ends. Priority shows in the order: the high-priority `a.com` and `b.org` URLs reached the back queues first. The cost of politeness shows too. The thread was busy for 2.4 of the 6.2 seconds, 39 percent, because with only four hosts it often had nothing it was allowed to fetch.

**Example (a fourth back queue).** The thread sat idle for more than half the crawl, yet giving the frontier a fourth back queue, one for each host, would not make it finish sooner. Run with four back queues, the same nine URLs still take 6.2 seconds, with the thread busy 39 percent of the time; with three it is the same. The fetches themselves take 2.4 seconds whatever the queues. The crawl cannot end before `b.org`'s second fetch, which must wait 5 seconds after its first. Back queues help only when there are more hosts with URLs waiting than queues to hold them. The remedy for idle time is more hosts, not more queues. With thousands of hosts in the back queues, some host is almost always due, which is why a real frontier keeps several times more back queues than threads.

{{demo: mercator-frontier | Step the example frontier one fetch at a time. Each row shows a queue's contents; the heap lists back queues by the time their host may next be contacted. Changing the wait after a fetch shows how the delay rule, not the priority, sets the pace of the crawl.}}

The trace, and the runs with other numbers of back queues, are produced by `tools/experiments/crawling/frontier_sim.py` in the site repository. The demo implements the same rules.

## Choosing the order

The trace began with priorities already attached to the nine URLs. They come from an **ordering policy**: a rule that scores a URL before its page has been fetched, from whatever the crawl knows so far.

The course text names the two ingredients (Manning, Raghavan, and Schütze, 2008, §20.2.3). The priority of a page should depend on its change rate and on its quality, both together, because many spam pages change completely on every fetch. For a page fetched before, the change rate comes from its fetch history, as [[crawl-freshness|freshness and recrawling]] describes. Some rules are explicit, such as always giving URLs from news services the highest priority. Quality is the hard part, since the crawler must judge a page it has not yet seen.

### Ordering by links seen so far

The evidence available before a fetch is the set of links that already point to the URL. Cho, Garcia-Molina, and Page (1998) separated two things. An **importance metric** says which pages the crawl is meant to collect first, such as pages with many in-links. An **ordering metric** is what the crawler can compute from the pages fetched so far and uses to pick the next URL. They compared three ordering metrics on 179,000 pages from Stanford University's web:

- **breadth-first**, the order of discovery;
- **backlink count**, the number of links to the URL found so far;
- **PageRank**, the link-based score defined later in this topic in [[pagerank|PageRank]], computed on the part of the graph crawled so far.

Ordering by PageRank reached the important pages soonest. It did so even when importance was defined as backlink count, where the backlink ordering might have been expected to win. Najork and Wiener (2001) later found, on 328 million pages, that plain breadth-first order also collects pages of high PageRank early. Breadth-first order needs no scores to be recomputed while the crawl runs.

**Example (backlink ordering on the toy web).** On the toy web of [[what-a-web-crawler-does|what a web crawler does]], ordering the frontier by backlink count changes one step. The rule is to fetch next the URL that the pages fetched so far link to most often, and on a tie the URL discovered first. The first five fetches are the same as in breadth-first order, because every waiting URL has one known in-link: the university's home, courses and news pages, the library's home page, and `uni.edu/csc790`. At that point the frontier holds `cal.org/?m=1` and `lib.org/catalog`. Breadth-first order takes the calendar page, which was discovered first. But the catalog now has two known in-links, from the library's home page and from `csc790`, against one for the calendar page, so backlink order takes the catalog. All six real pages are fetched in six steps instead of seven, and the calendar comes last. On this web the count of in-links puts the catalog ahead of the first page of the trap.

### Focused crawling

A crawler that wants pages on one subject, and not the whole web, is a **focused crawler**. It scores a URL by how likely its page is to be on the subject. Chakrabarti, van den Berg, and Dom (1999), who introduced the term, guide the crawl with two programs. A **classifier**, trained on example pages for each topic, estimates the relevance of every fetched page. A **distiller** finds pages that link to many relevant pages, which are good places to continue from. The classifier steers the frontier by one of two rules:

- the **hard focus rule** follows the links of a page only if the page is classified into a wanted topic, and otherwise prunes the crawl there;
- the **soft focus rule** prunes nothing, and gives each link found on a page a priority equal to that page's estimated relevance.

Both rest on the observation that pages tend to link to pages on the same subject. They are judged by the **harvest ratio**, the fraction of fetched pages that are relevant. In the paper's experiments (§4.2) the focused crawls kept acquiring relevant pages steadily, while an unfocused crawl started from the same pages soon lost its way.

**Example (hard focus on the toy web).** Under the hard focus rule the toy crawl needs no host limit to escape the calendar. Suppose the classifier judges every page of `uni.edu` and `lib.org` relevant and every page of `cal.org` irrelevant. The crawl fetches the six real pages and then `cal.org/?m=1`, which the relevant news page links to. That page is classified irrelevant, so its links are not followed, and the crawl ends after 7 fetches with an empty frontier. The quota of four, by comparison, fetched four calendar pages. A focused crawler still pays one fetch for each irrelevant page that a relevant page links to, since a page can be classified only after it has been fetched.

Both examples are computed by `tools/experiments/crawling/crawl_trace.py`.

## A crawl of this site

The frontier trace used made-up hosts and timings. The same steps hold up on real pages. To show it, a small crawler was run against a copy of this site served on the local machine, never against an outside server. It used:

- a first-in, first-out frontier;
- the URL normalization above;
- robots.txt checking;
- a 0.1-second delay between requests;
- a restriction to the site's own host.

The crawl was made while the site had 77 wiki articles, before this topic was written. The site has no robots.txt. The request for it, not counted in the table, returned 404, which under RFC 9309 means everything may be fetched. The script treats a server error on robots.txt as disallowing everything, as the RFC requires. It relies on Python's parser for matching rules, with the limits of its older versions described in [[crawler-politeness|politeness and robots.txt]].

| Measure | Value |
|---|---|
| Requests made | 106 |
| HTML pages parsed | 82 |
| Other files fetched and discarded (PDF, PowerPoint, PNG) | 24 |
| Links found in parsed pages | 1,640 |
| Links to other sites, not followed | 34 |
| Links to URLs already seen | 1,501 |
| Distinct links between crawled pages | 1,115 |
| Time taken | 12.6 seconds |

Starting from the home page, the crawl reached 1 page at depth 1, 3 at depth 2, 11 at depth 3, and 66 at depth 4. Every page the crawl reached is within four links of the home page. More than nine in ten links pointed to URLs already seen, which is why duplicate URL elimination has to be fast. Each wiki page links to the navigation pages and to related articles, so the same few URLs appear on nearly every page.

The 24 discarded files show a simple inefficiency. The crawler wanted only HTML, but it learned each file's type from the response, after downloading it in full. Checking the URL's extension first would have saved most of that transfer. So would reading the headers and closing the connection before the body arrives. On a large crawl, decisions like this one determine how much bandwidth goes to pages that will actually be indexed.

The same crawl's pages are used in [[near-duplicate-detection|near-duplicate detection]]. The script is `tools/experiments/crawling/sitecrawl.py` in the site repository.

## Worked problems

The course text's exercises for this section concern distributed crawling and are solved in [[distributed-crawling|distributed crawling and connectivity servers]]. The problems here are posed on this article's own examples: the normalization rules, the set of URLs seen, and the nine-URL frontier. The numbers are checked in `examples.py` and `frontier_sim.py`.

**Problem 1 (normalizing links).** Normalize each link by the safe steps: (a) `../sport/index.html#top` found on `https://News.Example.ORG:443/world/`; (b) `/x?id=7#frag` found on `http://example.com/a/b/c.html`; (c) `b.html` found on `http://example.com:8080/a/`; (d) `HTTP://EXAMPLE.COM:80` found on `https://example.com/a/b.html`; (e) `javascript:void(0)` found on the same page.

(a) `https://news.example.org/sport/index.html`. Resolving `..` against the directory `/world/` gives `/sport/index.html`. The host is lowercased, port 443 is the default for `https` and is removed, and the fragment is dropped.

(b) `http://example.com/x?id=7`. A link that starts with `/` replaces the whole path. The query is kept, because it is sent to the server, and the fragment is dropped.

(c) `http://example.com:8080/a/b.html`. The link is resolved against the directory `/a/`. Port 8080 is not the default for `http`, so it stays: a different port is a different server.

(d) `http://example.com/`. The link is absolute, so the page it was found on contributes nothing. Scheme and host are lowercased, port 80 is the default for `http`, and the empty path becomes `/`. The result keeps the scheme `http` and is therefore a different URL from `https://example.com/`. Whether the two serve the same page is the server's business.

(e) Discarded. The scheme is not `http` or `https`, so the link does not name a web page, like the `mailto:` link in the table above.

**Problem 2 (the earliest possible finish).** In the nine-URL trace the crawl ended at 6.2 seconds. Whatever order the frontier chooses, what is the earliest time at which those nine URLs can all have been fetched under the same delays? Is that time attainable?

A host with $n$ URLs and fetch time $d$ needs $n$ fetches and, between them, $n - 1$ waits of $10d$. Its last fetch therefore cannot end before $nd + (n-1) \cdot 10d$ after its first fetch begins:

| Host | URLs $n$ | Fetch time $d$ | $nd + 10(n-1)d$ |
|---|---|---|---|
| `a.com` | 3 | 0.2 | $0.6 + 4.0 = 4.6$ |
| `b.org` | 2 | 0.5 | $1.0 + 5.0 = 6.0$ |
| `c.net` | 2 | 0.1 | $0.2 + 1.0 = 1.2$ |
| `d.edu` | 2 | 0.3 | $0.6 + 3.0 = 3.6$ |

No crawl can end before 6.0 seconds, the bound for `b.org`. The trace took 0.2 seconds longer because it fetched `a.com/1` first, so `b.org`'s clock started at 0.2. The bound is attainable. Moving `b.org/1` to the head of the high-priority queue gives the fetches `b.org/1` at 0.0 to 0.5, `a.com/1` at 0.5 to 0.7, `d.edu/1` at 0.7 to 1.0, `c.net/1` at 1.0 to 1.1, `c.net/2` at 2.1 to 2.2, `a.com/2` at 2.7 to 2.9, `d.edu/2` at 4.0 to 4.3, `a.com/3` at 4.9 to 5.1 and `b.org/2` at 5.5 to 6.0. The thread is busy 2.4 of 6.0 seconds, 40 percent. Here the host with the largest bound sets the length of the crawl, and starting that host first is what attains the bound.

**Problem 3 (fingerprints that collide).** A crawl has seen $10^{10}$ URLs and stores each as a 64-bit fingerprint. If fingerprints behave like independent random 64-bit numbers, how many pairs of different URLs are expected to share a fingerprint? What if the fingerprints had 32 bits?

Two given URLs share a fingerprint with probability $2^{-64}$. The number of pairs of URLs is

$$\binom{10^{10}}{2} = \frac{10^{10}\,(10^{10} - 1)}{2} \approx 5 \times 10^{19},$$

and the expected number of colliding pairs is the number of pairs times the probability for each, by linearity of expectation:

$$\frac{5 \times 10^{19}}{2^{64}} = \frac{5 \times 10^{19}}{1.845 \times 10^{19}} = 2.71.$$

About three pairs of URLs among ten billion are confused, so about three pages are wrongly skipped as already seen. That is a negligible loss. With 32-bit fingerprints the same count is $5 \times 10^{19} / 2^{32} = 1.16 \times 10^{10}$ colliding pairs, more than one for every URL. There are only $2^{32} \approx 4.3 \times 10^{9}$ distinct 32-bit values, fewer than half the number of URLs, so more than half of the URLs would be wrongly taken as seen. The number of pairs grows with the square of the number of URLs, which is why the fingerprint needs about twice as many bits as it takes to count the URLs.

**Problem 4 (a shorter wait).** Rerun the nine-URL trace with a wait of 5 times the last fetch instead of 10. When does the crawl end, and how busy is the thread?

The lower bound of Problem 2 becomes $nd + 5(n-1)d$, which is largest for `b.org`: $1.0 + 2.5 = 3.5$ seconds. The simulation, with the same queues and selector, gives the fetches `a.com/1` at 0.0 to 0.2, `b.org/1` at 0.2 to 0.7, `d.edu/1` at 0.7 to 1.0, `c.net/1` at 1.0 to 1.1, `a.com/2` at 1.2 to 1.4, `c.net/2` at 1.6 to 1.7, `a.com/3` at 2.4 to 2.6, `d.edu/2` at 2.6 to 2.9 and `b.org/2` at 3.2 to 3.7. The crawl ends at 3.7 seconds, again 0.2 seconds after the bound because `b.org` started at 0.2. The fetches still take 2.4 seconds in total, so the thread is busy $2.4/3.7 = 65$ percent of the time, up from 39 percent. Halving the wait shortens this crawl from 6.2 to 3.7 seconds, and it raises the crawler's share of each server's time from 1/11 to 1/6. The wait multiple trades the crawler's idle time against the load on each host.

## What we have learned

A production crawler is the crawl loop divided into modules. The tests that run once per link must be the cheapest, because most links lead somewhere already seen, as 1,501 of 1,640 did on this site. The frontier separates priority from politeness: front queues decide which URLs come next, and per-host back queues with a heap of due times decide when each host may be contacted. The nine-URL trace honored every delay, and its idle time would fall only with more hosts, not more queues. The priorities come from an ordering policy, such as the count of known in-links or, in a focused crawl, a classifier's estimate of relevance.

One module was left thin. The content test catches only exact copies, yet much of the web's copying is inexact: the same story with a different date, or the same page with a different menu. [[near-duplicate-detection|Near-duplicate detection]] shows how a crawler can tell that two pages are nearly the same, among billions, without comparing every pair.

## References

- Chakrabarti, S., van den Berg, M., and Dom, B. (1999). Focused crawling: A new approach to topic-specific Web resource discovery. *Computer Networks*, 31(11–16), 1623–1640.
- Cho, J., Garcia-Molina, H., and Page, L. (1998). Efficient crawling through URL ordering. *Computer Networks and ISDN Systems*, 30(1–7), 161–172.
- Heydon, A., and Najork, M. (1999). Mercator: A scalable, extensible web crawler. *World Wide Web*, 2(4), 219–229.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 20.2. Cambridge University Press.
- Najork, M., and Heydon, A. (2002). High-performance web crawling. In J. Abello, P. M. Pardalos, and M. G. C. Resende (Eds.), *Handbook of Massive Data Sets*, 25–45. Kluwer Academic Publishers.
- Najork, M., and Wiener, J. L. (2001). Breadth-first search crawling yields high-quality pages. In *Proceedings of the Tenth International World Wide Web Conference (WWW10)*, 114–118.
- Olston, C., and Najork, M. (2010). Web crawling. *Foundations and Trends in Information Retrieval*, 4(3), 175–246.
