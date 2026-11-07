---
title: Politeness and robots.txt
summary: How a crawler avoids burdening the sites it visits. Rate limits and one connection per host, identifying the crawler, and the Robots Exclusion Protocol, with its rules for matching, error handling, and caching as standardized in RFC 9309, and a pitfall in Python's parser.
tags: information retrieval, web crawling, robots.txt
topic: web-crawling
---

A crawler is a guest on every server it visits. Each request costs the server something, and the crawler gets the benefit. **Politeness** is the set of practices that keep that cost acceptable to the server's owner. It matters ethically, since a careless crawler can slow or break a small site, and practically, since site operators block crawlers that misbehave. Manning, Raghavan, and Schütze (2008, §20.1.1) list it with robustness as one of the two features a crawler must have.

## Rate limits

The most important rule is the simplest: don't send requests to one server too quickly. Common practice is to keep at most one connection open to a host at a time and to wait between requests to the same host. A common heuristic, described by Manning, Raghavan, and Schütze (2008, §20.2.3) in their account of the Mercator crawler's design (Heydon and Najork, 1999), sets the wait adaptively, at about ten times the duration of the last fetch from that host. A server that responds slowly, perhaps because it is busy, is automatically visited less often.

A crawler with many threads must enforce this across all of them. The [[crawler-architecture|URL frontier]] does it by keeping a separate queue for each host and giving each queue to one thread at a time.

Servers can also ask a crawler to slow down. A response with status 429 (Too Many Requests) or 503 (Service Unavailable), especially with a `Retry-After` header, means the crawler should back off from that host, not retry at once.

## Identifying the crawler

Every HTTP request carries a `User-Agent` header. A polite crawler sends a name that is distinct from any browser's, with a URL or email address where the site's operator can learn what the crawler is and how to contact its owner. Site operators who find unfamiliar traffic in their logs can then decide whether to allow it, write robots.txt rules for it, or ask for changes, rather than blocking it outright.

## The Robots Exclusion Protocol

Martijn Koster proposed the **Robots Exclusion Protocol** in 1994, and crawlers followed it for nearly three decades as an informal convention. It was standardized as RFC 9309 in 2022 (Koster, Illyes, Zeller, and Sassman, 2022). A site publishes its rules in a plain text file at the root of the host, such as `https://example.com/robots.txt`. A crawler fetches that file before anything else on the host and obeys it.

The file consists of groups. Each group begins with one or more `User-agent` lines naming the crawlers it applies to, followed by `Allow` and `Disallow` rules giving path prefixes. A group for `*` applies to any crawler without a group of its own. A `Sitemap` line, outside the groups, gives the location of a sitemap listing the site's URLs.

```
User-agent: *
Disallow: /private/
Disallow: /confidential/
Disallow: /other/
Allow: /other/public/

User-agent: FavoredCrawler
Disallow:

Sitemap: http://mysite.com/sitemap.xml.gz
```

Under this file, crawlers in general may fetch anything except paths under `/private/`, `/confidential/`, and `/other/`, but they may fetch paths under `/other/public/`. A crawler named `FavoredCrawler` is matched by its own group, whose empty `Disallow` forbids nothing, so it may fetch everything.

### Matching rules

RFC 9309 settles several points that the original convention left open:

- **The most specific rule wins.** When several rules match a path, the one with the longest path pattern applies, regardless of the order of the lines. That is why `/other/public/c.html` is allowed above: `Allow: /other/public/` is longer than `Disallow: /other/`. If an `Allow` and a `Disallow` match equally, `Allow` applies.
- **A crawler obeys one group.** It uses the group whose `User-agent` matches its name, compared without regard to case, and only if there is none, the `*` group. The rules of its own group are not combined with those of the `*` group, though several groups naming the same crawler are merged into one.
- **Paths are case-sensitive**, and `*` (any characters) and `$` (end of the path) may be used in patterns.

### When the file is missing or unreachable

The status code of the robots.txt request matters:

- **Success (2xx):** parse and obey the file.
- **Unavailable (4xx, such as 404):** the site has no rules, and the crawler may fetch anything.
- **Unreachable (5xx or network failure):** the crawler must assume that everything is disallowed. If the error persists for more than 30 days, it may fall back to a cached copy, or treat the file as unavailable.

The asymmetry is deliberate. A missing file is a statement that there are no restrictions. A server error says nothing, and an unreachable server is a poor one to start crawling. Crawlers may cache robots.txt, but generally for no more than 24 hours, so that changes take effect within a day.

### Crawl-delay and other extensions

Many robots.txt files contain a `Crawl-delay` line giving a number of seconds to wait between requests. It is not part of RFC 9309. Some crawlers honor it and others, including Google's, ignore it. A crawler that honors it should still apply its own limits as well.

### What robots.txt is not

The protocol is a request, not a lock. A malicious crawler can ignore it, and a robots.txt file listing private paths tells everyone where they are. It is not a security mechanism, and content that must not be fetched needs authentication. It is also not a statement of legal permission. Terms of service, copyright, and data protection law apply whether or not a path is disallowed.

## A pitfall in Python's parser

Python's standard library includes a robots.txt parser, `urllib.robotparser`. Run on the file above, it disallows `/other/public/c.html`. The parser applies the first rule in the file that matches the path, as the original convention did, and the `Disallow: /other/` line comes first. Under RFC 9309, the longer `Allow` rule wins and the path is allowed. Listing the `Allow` line before the `Disallow` line makes Python's parser agree with the standard. The difference errs toward fetching less, so it is safe for a polite crawler, but a crawler that needs the standard's behavior must use a parser that implements longest-match. The check is in `tools/experiments/crawling/examples.py` in the site repository.

## References

- Heydon, A., and Najork, M. (1999). Mercator: A scalable, extensible web crawler. *World Wide Web*, 2(4), 219–229.
- Koster, M. (1994). A standard for robot exclusion. Published on the web at robotstxt.org.
- Koster, M., Illyes, G., Zeller, H., and Sassman, L. (2022). *Robots Exclusion Protocol*. RFC 9309, Internet Engineering Task Force.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 20.1–20.2. Cambridge University Press.
