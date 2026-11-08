---
title: Crawler Architecture
summary: The modules of a web crawler and how URLs flow between them. Fetching and DNS resolution, parsing, URL normalization, filtering and duplicate URL elimination, the content-seen test, and the URL frontier with its priority and politeness queues, illustrated by a crawl of this site.
tags: information retrieval, web crawling, architecture
topic: web-crawling
---

The [[what-a-web-crawler-does|crawl loop]] is short: take a URL, fetch it, extract links, add them to the list. A crawler that must run for months, fetch hundreds of pages a second, and stay [[crawler-politeness|polite]] to every host divides that loop into modules, each solving one problem. This article follows the architecture in Manning, Raghavan, and Schütze (2008, §20.2), which is based on the Mercator crawler (Heydon and Najork, 1999; Najork and Heydon, 2002), and then shows the same steps in a small crawl of this site. Olston and Najork (2010) survey the field more broadly.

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

### DNS resolution

Every new host requires a DNS lookup, which can take a second or more, and the standard lookup functions in many libraries block the thread that calls them. At hundreds of fetches a second, DNS becomes a bottleneck. Large crawlers run their own asynchronous resolvers and keep a cache of recent results, since links in a page usually point to hosts seen recently (Manning, Raghavan, and Schütze, 2008, §20.2.2).

### Fetching and parsing

The fetcher sends an HTTP request and handles what comes back: redirects, errors, timeouts, and responses of the wrong type. It should check the `Content-Type` header, and the size, before reading a whole response. The parser then extracts the text for the indexer and the targets of the page's links. HTML found on the web is often malformed, so parsers must be forgiving.

### Content seen?

Much of the web is copied. If a page's content has been fetched before under another URL, there is no point indexing it again or following its links. The crawler computes a **fingerprint** of each page's content, such as a 64-bit hash, and checks it against those of pages already fetched. Exact fingerprints catch only identical copies. [[near-duplicate-detection|Near-duplicate detection]] covers shingling, which also catches copies that differ slightly.

### URL normalization

Before a link can be checked for duplicates, it must be reduced to a canonical form, since many strings name the same page. The safe steps, which follow from the URL standard, are:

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

Further steps are tempting but depend on the site. Removing a trailing slash, sorting query parameters, dropping session identifiers, or ignoring the case of the path can merge URLs that a particular server treats differently. Many pages also declare a preferred URL for themselves with a `<link rel="canonical">` element, which a crawler can use as a hint.

### URL filter and duplicate elimination

The **URL filter** discards links the crawler should not fetch: those disallowed by the host's robots.txt, which the filter caches for each host, and those excluded by the crawler's own rules, such as other domains in a focused crawl, file types it cannot use, or URLs that are suspiciously long or deep. Since a URL may wait in the frontier for days while the host's robots.txt changes, Manning, Raghavan, and Schütze (2008, §20.2.1) repeat the robots.txt check immediately before the fetch. **Duplicate URL elimination** then checks each surviving link against the set of URLs already seen. On a large crawl this set holds billions of URLs, so it is stored as fingerprints of URLs, sorted and kept largely on disk, with a cache in memory (Heydon and Najork, 1999).

## The URL frontier

The frontier decides the order of the crawl, and it has two competing jobs. It should fetch important pages first and revisit pages that change often. It must also never send two requests to the same host at once and must wait between requests to a host. Mercator's frontier separates the two jobs into two sets of queues (Najork and Heydon, 2002; Manning, Raghavan, and Schütze, 2008, §20.2.3).

- **Front queues handle priority.** Each new URL is given a priority from 1 to $F$, based on signals such as its estimated quality or how often its page has changed, and placed in the front queue for that priority. When a back queue needs refilling, a selector picks a front queue, favoring the high-priority ones but taking from all of them.
- **Back queues handle politeness.** Each back queue holds URLs from a single host, and a table records which host each queue serves. URLs taken from the front queues are routed to the back queue of their host, and when a back queue empties, it is assigned a new host.
- **A heap schedules the hosts.** Each back queue has an entry in a heap, keyed by the earliest time its host may be contacted again. A thread takes the back queue at the top of the heap, waits if that time has not yet arrived, fetches one URL, and puts the queue back with a new time, set by the delay rules of [[crawler-politeness|politeness]].

With this design, priority decides which URLs reach the back queues and politeness decides when each host is visited. Mercator's designers used about three times as many back queues as crawler threads, so that threads rarely wait for a host to become available.

## A crawl of this site

To see these steps on real pages, a small crawler was run against a copy of this site served on the local machine, never against an outside server. It used a first-in, first-out frontier, the URL normalization above, robots.txt checking, a 0.1-second delay between requests, and a restriction to the site's own host. The crawl was made while the site had 77 wiki articles, before this topic was written. The site has no robots.txt, and the request for it, not counted in the table, returned 404, which under RFC 9309 means everything may be fetched. The script treats a server error on robots.txt as disallowing everything, as the RFC requires, but relies on Python's parser for matching rules, with the limits of its older versions described in [[crawler-politeness|politeness and robots.txt]].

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

Starting from the home page, the crawl reached 1 page at depth 1, 3 at depth 2, 11 at depth 3, and 66 at depth 4, so every page the crawl reached is within four links of the home page. More than nine in ten links pointed to URLs already seen, which is why duplicate URL elimination has to be fast. Each wiki page links to the navigation pages and to related articles, so the same few URLs appear on nearly every page.

The 24 discarded files show a simple inefficiency. The crawler wanted only HTML, but it learned each file's type from the response, after downloading it in full. Checking the URL's extension first, or reading the headers and closing the connection before the body arrives, would have saved most of that transfer. On a large crawl, decisions like this one determine how much bandwidth goes to pages that will actually be indexed.

The same crawl's pages are used in [[near-duplicate-detection|near-duplicate detection]]. The script is `tools/experiments/crawling/sitecrawl.py` in the site repository.

## References

- Heydon, A., and Najork, M. (1999). Mercator: A scalable, extensible web crawler. *World Wide Web*, 2(4), 219–229.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 20.2. Cambridge University Press.
- Najork, M., and Heydon, A. (2002). High-performance web crawling. In J. Abello, P. M. Pardalos, and M. G. C. Resende (Eds.), *Handbook of Massive Data Sets*, 25–45. Kluwer Academic Publishers.
- Olston, C., and Najork, M. (2010). Web crawling. *Foundations and Trends in Information Retrieval*, 4(3), 175–246.
