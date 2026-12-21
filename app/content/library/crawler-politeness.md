---
title: Politeness and robots.txt
summary: How a crawler avoids burdening the sites it visits. One connection per host and a wait of ten times the last fetch, the share of a server's time that rule takes and what it costs the crawler in hosts, and the signals a server can send. Identifying the crawler. The Robots Exclusion Protocol from Koster's 1994 convention to RFC 9309 (2022): groups, longest-match rules worked on Croft, Metzler and Strohman's example file, wildcards, the status of the robots.txt request, caching, and what robots.txt is not. Where Python's parser departed from the standard before 2026. Worked problems on rates, wildcard rules, the hosts a thread needs, and status codes.
tags: information retrieval, web crawling, robots.txt
parent: web-crawling
---

A crawler that waits ten times its last fetch from a host before returning is connected to that host about 1/11 of the time, some 9 percent, whatever the host's speed, if fetch times are steady. With a wait of $k$ times the fetch, one thread needs $k + 1$ hosts in rotation to stay busy. Under RFC 9309 (2022), robots.txt rules are read by longest match regardless of order, a crawler obeys only its own group, a 4xx response for the file permits everything, and a 5xx response or network failure permits nothing. Python's `urllib.robotparser` applied the first matching rule and ignored wildcards until 3.13.14, 3.14.5 and 3.15.0 beta 1 (2026). Limits: the share is of connection time, not server load; robots.txt is a request, not access control.

A crawler that fetches hundreds of pages a second can send all of them to one server. Croft, Metzler and Strohman (2010, §3.2.2) describe how it happens: the crawler fetches a company's home page, adds every link on it to its queue, and then tries to fetch those pages at once, and since many of them sit on the same server, a modest server may spend all its time answering the crawler instead of its users. The web's first crawlers did this. Koster (1994) records that in 1993 and 1994 some robots "swamped servers with rapid-fire requests" and others wandered into "very deep virtual trees" and scripts "with side-effects (such as voting)". Two questions follow from those incidents: how often a crawler may contact one server, and how a server's owner says which pages a crawler may fetch at all. A wait that grows with the server's response time answers the first, and the robots.txt file, read by the rules of RFC 9309, answers the second.

**Politeness** is the set of practices that keep a crawler's cost acceptable to the owners of the servers it visits. Manning, Raghavan and Schütze (2008, §20.1.1) list it with robustness as one of the two features a crawler must provide, and describe it as respect for the "implicit and explicit policies" by which servers regulate "the rate at which a crawler can visit them". The implicit policy is a reasonable rate; the explicit one is the robots.txt file. A crawler that ignores the first can slow a small site for its human users, and a barrage of requests "may be construed as a denial-of-service attack" (Olston and Najork, 2010, §2.3.1).

This page assumes the crawl loop of [[what-a-web-crawler-does|What a Web Crawler Does]]. It is the library's home of the ten-times rule and its arithmetic, of the Robots Exclusion Protocol (its groups, matching rules and status codes), and of the differences between Python's parser and the standard. The frontier that enforces the waits is built in [[crawler-architecture|Crawler Architecture]]. The page follows Manning, Raghavan and Schütze (2008, §§20.1.1, 20.2.1 and 20.2.3), Croft, Metzler and Strohman (2010, §3.2.2), Olston and Najork (2010, §2.3.1) and RFC 9309 (Koster, Illyes, Zeller and Sassman, 2022). The arithmetic and the rule tables are checked by `tools/experiments/crawling/examples.py`, the frontier trace and the hosts-per-thread simulation by `frontier_sim.py` in the same folder, and the figure is drawn by `tools/figures/crawler-politeness.py`.

## Rate limits: one connection and a wait that scales with the fetch

A crawler's first rate limit is to keep at most one request open to a host at a time. Heydon and Najork (1999, §3.2) built it into the Mercator crawler because "it is considered socially unacceptable to have multiple HTTP requests pending to the same server": each host's URLs went to one subqueue, served by one thread. Croft, Metzler and Strohman (2010, §3.2.2) state the same rule, and add that crawlers wait "at least a few seconds, and sometimes minutes" between requests to the same server.

One connection is not enough on its own. A thread that fetches a host's pages one after another, with no gap, still occupies the server without pause; Manning, Raghavan and Schütze (2008, §20.2.3) note that a burst of requests to one host "might occur even if we were to constrain the crawler so that at most one thread could fetch from any single host at any time". So the crawler also waits between requests to the same host. The wait can be fixed, as in Croft, Metzler and Strohman's example of one page every 30 seconds per server (§3.2.2), or it can follow the server.

**The ten-times rule.** A common heuristic sets the wait to about ten times the duration of the last fetch from that host. Manning, Raghavan and Schütze (2008, §20.2.3) give it as a gap "an order of magnitude larger than the time taken for the most recent fetch", with ten times as their example. Olston and Najork (2010, §2.3.1, pp. 187–188) describe the Mercator crawler's version: after downloading a URL in time $x$, the thread may not return to that host until $k x$ has passed, where $k$ is a "politeness parameter", "typically 10".

The rule bounds the crawler's share of any server, and the bound does not depend on the server's speed. Suppose each fetch from a host takes $d$ seconds and the crawler then waits $10d$ before the next. Each cycle lasts $d + 10d = 11d$, and the crawler holds a connection to the server for $d$ of it. Its share is

$$\frac{d}{11d} = \frac{1}{11} \approx 0.091,$$

about 9 percent, because $d$ cancels. With a general multiple $k$, the same steps give $1/(k + 1)$. In words: a crawler that waits $k$ times each fetch is connected to a host one part in $k + 1$ of the time, on a fast host or a slow one. Olston and Najork (2010, §2.3.1) put the property as "the crawler consumes a bounded fraction of the web server's resources". Two conditions sit under the arithmetic. The next fetch must take about as long as the last, since the wait is set by the last fetch; and $d$ is measured by the crawler, so it includes network delay as well as the server's work, and the share is a share of connection time, not of the server's processor or bandwidth (the site's reading of what $d$ measures).

In absolute terms the rate follows the server. A host that answers in 0.1 seconds can be fetched once every 1.1 seconds, about 78,500 times a day. One that takes half a second is fetched at most once every 5.5 seconds, about 15,700 times a day. `examples.py` checks both, rounded to the nearest hundred, from $86{,}400 / (11d)$.

**Example (a server under load).** When a server that usually answers in 0.1 seconds comes under load and starts taking 0.5 seconds, the crawler does not take a larger share of the struggling server's time. Its share stays at 1/11, because $d$ cancels. What changes is the rate, which falls from about 78,500 fetches a day to about 15,700. The crawler slows down with the server without having to detect the load at all: the server's own response time sets the pace. A fixed wait of 30 seconds would keep the same rate whether the server was idle or struggling. Olston and Najork (2010, §2.3.1) draw a consequence: the adaptive policy "is biased toward well-provisioned web sites", since slow servers yield fewer pages in a given time, and they argue that this suits search engines because "large and popular web sites tend also to be well-provisioned".

### What the waits cost the crawler

A crawler with many threads must enforce the waits across all of them. The [[crawler-architecture|URL frontier]] does it by keeping a separate queue for each host and giving each queue to one thread at a time. The timeline below comes from the small frontier traced in [[crawler-architecture|Crawler Architecture]]: one thread, four hosts with fetch times of 0.2, 0.5, 0.1 and 0.3 seconds, and the ten-times rule.

{{figure: politeness-timeline.svg | Fetches (solid bars) and enforced waits (hatched) for four hosts served by one crawler thread. Each wait is ten times the fetch before it, so the slow host b.org is not visited again for 5 seconds. Notice the gaps where no bar appears: the thread switches between hosts during the waits, and is idle when no host is due.}}

Two things are visible in the trace. Requests to any one host are spread out, while the thread moves between hosts to fill the waits: `b.org` waits 5.0 seconds between its two fetches, and `a.com` 2.0 seconds between each of its three. And with only four hosts, the thread is idle much of the time. It is busy for 2.4 of the 6.2 seconds, 39 percent, because at the other moments every host is still in its waiting period.

How many hosts a thread needs follows from the same arithmetic as the share. Under the ten-times rule, each host can give a thread at most $d$ seconds of fetching in every $11d$, so a thread kept fetching needs about eleven hosts in rotation, and with a multiple $k$ it needs $k + 1$ (Problem 3 derives it and checks it by simulation). Croft, Metzler and Strohman (2010, §3.2.2) give the scale for a whole crawler with a fixed wait: one that fetches 100 pages a second, and may contact each server at most once every 30 seconds, needs URLs from at least $100 \times 30 = 3{,}000$ different servers waiting in its queue, and since many URLs share a server, "tens of thousands of URLs" before it reaches its peak rate. Both counts are a fetch rate times the time a host stays unavailable (the site's connection between the two). Politeness therefore costs a crawler nothing in total throughput only when it has many hosts to choose from.

### Signals from the server

A server can also ask a crawler to slow down, in words. Status 429 (Too Many Requests) says that the client "has sent too many requests in a given amount of time", and the response "MAY include a Retry-After header indicating how long to wait" (Nottingham and Fielding, 2012, §4). Status 503 (Service Unavailable) says that the server is unable to handle the request "due to a temporary overload or scheduled maintenance", again optionally with `Retry-After` (Fielding, Nottingham and Reschke, 2022, §15.6.4). The header gives either a date or a number of seconds to wait (§10.2.3). A crawler that receives either status should back off from that host rather than retry at once. The signals are optional, though: the same standard notes that a server need not send 503 when overloaded, and "Some servers might simply refuse the connection" (§15.6.4). The ten-times rule does not wait for a signal, which is why it suits a crawler that cannot count on one (the site's reading).

## Identifying the crawler

The HTTP standard says that a client "SHOULD send a User-Agent header field in each request", naming the software that sent it, and encourages implementations not to use "the product tokens of other implementations" to declare compatibility with them (Fielding, Nottingham and Reschke, 2022, §10.1.5). RFC 9309 (§2.2.1) ties this header to robots.txt. A crawler has a name, its **product token**, made of letters, underscores and hyphens, which it uses to find the rules meant for it. The token "SHOULD be a substring" of the `User-Agent` header, and the header "SHOULD describe the purpose of the crawler". The RFC's example is `Mozilla/5.0 (compatible; ExampleBot/0.1; https://www.example.com/bot.html)`, whose link leads to a page describing the crawler. An operator who finds unfamiliar traffic in the logs can then read what the crawler is for and write robots.txt rules addressed to its token, which is possible only because the token in the header matches the one the crawler looks for in the file.

## The Robots Exclusion Protocol

Rate limits govern how often a crawler visits. A site's owner may also want to say where it may not go at all. Koster's "A Standard for Robot Exclusion" did this from 1994. It records "a consensus on 30 June 1994 on the robots mailing list" and is candid about its standing: "It is not an official standard backed by a standards body", and "It is not enforced by anybody". A site placed a plain text file at `/robots.txt`, so that a robot could learn the site's policy "with only a single document retrieval". The file held records, each beginning with one or more `User-agent` lines and followed by `Disallow` lines. A `Disallow` value was a prefix: "any URL that starts with this value will not be retrieved". A record for `*` applied to any robot that matched no other record.

The 1994 format had no way to make an exception inside a disallowed directory. Koster's Internet-Draft of 1996, "A Method for Web Robots Control", added an `Allow` line, and with it a question the first format never raised: once a path can match both an `Allow` and a `Disallow`, which wins? With `Disallow` lines alone, any match forbids the path and the order of the lines cannot matter. The draft answered that the lines are tried "in the order they occur in the record. The first match found is used" (Koster, 1996, §3.2.2). It also told robots to fetch the file "before visiting other URLs on the site" (§3), to treat a 404 response as "no instructions" (§3.1), and to cache the file for 7 days when the server gives no other expiry (§3.4). The draft carried an expiry date of June 1997, and the protocol stayed an informal convention until 2022.

It was standardized as RFC 9309 in September 2022 (Koster, Illyes, Zeller and Sassman, 2022), which "specifies and extends" the 1994 method and adds "instructions for handling errors, and instructions for caching". On the question the 1996 draft had settled by order, the RFC settled it the other way: the most specific rule wins, wherever it stands in the group.

### Groups and rules

Under RFC 9309 (§2.1), the file consists of **groups**. Each group begins with one or more `User-agent` lines naming the crawlers it applies to, followed by **rules**: `Allow` and `Disallow` lines, each giving a path pattern. A group for `*` applies to any crawler without a group of its own. Other records, such as `Sitemap`, may be interpreted by crawlers, but they "MUST NOT terminate a group" (§2.2.4); a `Sitemap` line gives the location of a sitemap listing the site's URLs.

The running example on this page is the file Croft, Metzler and Strohman (2010, Figure 3.3) give, read here under the RFC's rules.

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

Under this file, crawlers in general may fetch anything except paths under `/private/`, `/confidential/` and `/other/`, but they may fetch paths under `/other/public/`. A crawler named `FavoredCrawler` is matched by its own group, whose empty `Disallow` matches no path, so it may fetch everything.

That summary relies on a rule it has not stated. The path `/other/public/c.html` matches both `Disallow: /other/` and `Allow: /other/public/`. Under RFC 9309 the longer rule wins, here the `Allow`, and it does not matter that the `Disallow` line comes first. Under the 1996 draft's first-match rule the `Disallow` would win, and the path would be forbidden.

### Matching rules

RFC 9309 fixes the matching rules as follows:

- **The most specific rule wins.** When several rules match a path, the crawler uses "the match that has the most octets", regardless of the order of the lines (§2.2.2). That is why `/other/public/c.html` is allowed above: `Allow: /other/public/` is longer than `Disallow: /other/`. If an `Allow` and a `Disallow` are equivalent, the RFC says the `Allow` "SHOULD be used". If no rule matches, the path is allowed, and `/robots.txt` itself is always allowed.
- **A crawler obeys one group.** It finds the group whose `User-agent` matches its product token, compared without regard to case. Several groups naming the same token "MUST be combined into one group". Only if no group names it does the crawler obey the `*` group (§2.2.1). The rules of the `*` group are therefore not added to a crawler's own group.
- **Matching starts at the first character of the path and should be case-sensitive** (§2.2.2), and crawlers must support two special characters in patterns: `*` for "0 or more instances of any character" and `$` for "the end of the match pattern" (§2.2.3).

Applied to the example file, a crawler without a group of its own uses the `*` group, finds every rule whose path is a prefix of the requested path, and keeps the longest:

| Path requested | Rules that match (pattern length) | Longest | Result |
|---|---|---|---|
| `/index.html` | none | | allowed |
| `/private/a.html` | `Disallow: /private/` (9) | `Disallow` | disallowed |
| `/other/b.html` | `Disallow: /other/` (7) | `Disallow` | disallowed |
| `/other/public/c.html` | `Disallow: /other/` (7), `Allow: /other/public/` (14) | `Allow` | allowed |
| `/otherwise.html` | none | | allowed |

The last row is a reminder that rules are prefixes of the path as characters, not directories. `Disallow: /other/` does not match `/otherwise.html`, because of the final slash, but `Disallow: /other` would. Koster's 1994 text makes the same point with `/help`, which disallows both `/help.html` and `/help/index.html`, while `/help/` disallows only the second.

**Example (a longer `Disallow`).** If the file also contained the line `Disallow: /other/public/c` in the `*` group, a general crawler could no longer fetch `/other/public/c.html`. Three rules now match: `Disallow: /other/` (7 characters), `Allow: /other/public/` (14) and `Disallow: /other/public/c` (15). The longest is the new `Disallow`, so the path is disallowed. Other files under `/other/public/`, such as `/other/public/d.html`, are still allowed, because the new rule does not match them.

**What "most octets" counts when a rule has a wildcard.** Without wildcards, a rule's length and the length of the path it matches are the same number. With a wildcard they differ, and implementations count different things. Google's documentation uses "the most specific rule based on the length of the rule path", and in a conflict between rules of equal length "the least restrictive rule" (Google Search Central, n.d.). Its own example: for `/page.php5`, `Allow: /page` and `Disallow: /*.ph` both have 5 characters, so Google applies the `Allow`. Python's parser, in the source of its main branch read on 21 December 2026, counts instead, for a rule with a wildcard, the characters of the path that the rule matched (`RuleLine.applies_to` returns the end of the match). There `Disallow: /*.ph` matches `/page.ph`, 8 characters against the `Allow`'s 5, so the same path is disallowed. The RFC's wording admits both readings (the site's reading). On every path in this page's tables and problems the two counts give the same verdict.

### When the file is missing or unreachable

The status code of the robots.txt request decides what a crawler may do when there is no file to read (RFC 9309, §2.3.1):

- **Success (2xx):** parse the file and follow its rules.
- **Redirect (3xx):** follow it; a crawler "SHOULD follow at least five consecutive redirects", and the rules it reaches apply to the host it started from.
- **Unavailable (4xx, such as 404):** the crawler "MAY access any resources on the server".
- **Unreachable (5xx or a network failure):** the file is "undefined", and the crawler "MUST assume complete disallow". If this lasts "a reasonably long period of time (for example, 30 days)", the crawler may treat the file as unavailable or keep using a cached copy.

**Example (a common misstatement).** "A crawler that cannot read the rules is free to ignore them" is true of one failure and false of the other. A 4xx response is an answer from the server: there is no file, so there are no rules. A 5xx response or a failed connection is no answer, and the RFC calls the file undefined rather than empty. Reading silence as a complete disallow keeps a crawler off a server that is already failing, and off paths a temporarily broken file would have forbidden (the site's reading; the RFC states the rule without giving a reason). The 1996 draft required behavior only for success and for 404, and recommended the rest: treat 401 or 403 as a complete restriction, "defer visits to the site" after a temporary failure until the file can be retrieved, and follow redirects (§3.1). Its caution after a failure is the same as the RFC's; its treatment of 401 and 403 is not.

Crawlers may cache robots.txt, but they "SHOULD NOT use the cached version for more than 24 hours, unless the robots.txt file is unreachable" (§2.4), where the 1996 draft's default had been 7 days. A site's change to its rules therefore reaches a compliant crawler within a day. The same concern decides when a crawler checks the rules. Manning, Raghavan and Schütze (2008, §20.2.1) note that a URL may wait in the frontier "for days or even weeks", during which the host's robots.txt can change, so the check is made "immediately before attempting to fetch a web page", from a cached copy of the file, and not when the URL is first found. The RFC also asks crawlers to limit how much of the file they parse, with a limit of at least 500 kibibytes (§2.5).

Large crawlers state their own policies within these rules. Google's documentation, last updated 4 December 2026, treats a 429 response for robots.txt like a 5xx error rather than as an unavailable file. After a 5xx or 429, Google stops crawling the site for the first 12 hours, uses its last good copy for up to 30 days, and then, if the site is otherwise available, behaves as if there were no robots.txt (Google Search Central, n.d.).

### Crawl-delay and other extensions

Many robots.txt files contain a `Crawl-delay` line giving a number of seconds to wait between requests. It is not part of RFC 9309, which lets crawlers interpret records outside the protocol but does not require them to (§2.2.4). Some crawlers honor it and others do not. Google's documentation lists `user-agent`, `allow`, `disallow` and `sitemap` as the fields it supports and says that "other fields such as crawl-delay aren't supported" (Google Search Central, n.d.). Python's parser reads the line and reports it through its `crawl_delay()` method, but its `can_fetch()` does not apply it; waiting is left to the crawler. A fixed delay does not lengthen when the server slows down, so a crawler that honors `Crawl-delay` still needs its own adaptive wait as well.

### What robots.txt is not

A `Disallow` line is a request, not a lock. RFC 9309 says so twice: its rules "are not a form of access authorization" (§1), and "Listing paths in the robots.txt file exposes them publicly and thus makes the paths discoverable" (§3). A crawler that ignores the file can fetch every disallowed path, and the file tells it where they are. Content that must not be fetched needs real access control, such as HTTP authentication, which is the remedy the RFC names (§3). The protocol grants nothing either: it describes rules that crawlers "are requested to honor" (§1), and it says nothing about whether fetching an allowed path is permitted by a site's terms of service or by law.

## Pitfalls in Python's parser

Python's standard library has a robots.txt parser, `urllib.robotparser`. Its docstring in Python 3.11 says that the protocol "is implemented as specified in http://www.robotstxt.org/norobots-rfc.txt", which is Koster's 1996 draft, not the 1994 convention or RFC 9309. The parser's departures from RFC 9309 before 2026 follow from that choice and from what it left out. `examples.py`, run on Python 3.11.0, checks three of them:

- **It applied the first matching rule in the group, as the 1996 draft says, not the most specific one.** Run on the example file, it disallowed `/other/public/c.html`, because the `Disallow: /other/` line comes first. Under RFC 9309 the longer `Allow` wins and the path is allowed. In the opposite order, `Allow: /a/` followed by `Disallow: /a/b/`, it allowed `/a/b/x`, which the standard disallows.
- **It did not support the wildcards** `*` and `$` in paths. It treated them as ordinary characters, so a rule such as `Disallow: /*.pdf` matched nothing and `/f.pdf` was allowed.
- **It did not merge groups** that name the same crawler. Only the first such group was used, so a second group's `Disallow: /b/` did not stop `/b/1`.

The differences err in both directions. The first-match rule can forbid what a site allows (`/other/public/c.html`) or allow what it forbids (`/a/b/x`), and so can the missing wildcards and merging. The examples above allow what a site forbids, but a wildcard `Allow` or an `Allow` in a second group is lost the same way, and then the parser forbids what the site allows. For a made-up file whose only group is `Allow: /*.html` followed by `Disallow: /`, RFC 9309 allows `/a.html`, because the `Allow` matches all 7 of its characters against the `Disallow`'s 1, while a parser that reads `*` as an ordinary character finds no match for the `Allow` and forbids the page. 

Python's changelog records the change as "Support RFC 9309 in urllib.robotparser" (issue gh-138907), under 3.15.0 beta 1 (7 May 2026), 3.14.5 (10 May 2026) and 3.13.14 (10 June 2026) (Python Software Foundation, 2026a). From those versions on, the parser implements the longest match, the wildcards and the merging of groups. The changelog of the 3.12 series, through 3.12.16, has no such entry, so the 3.12 releases keep the old behavior, as Python 3.11.0 does in `examples.py`. A later entry, gh-79638, makes the parser "Disallow all access ... if the robots.txt file is unreachable due to server or network errors", under 3.15.0 beta 4 (18 July 2026), 3.13.15 and 3.14.7 (5 August 2026).

One difference remained in the parser's source when it was read on 21 December 2026 (the method `read` in `Lib/urllib/robotparser.py` on the main branch; Python Software Foundation, 2026b): a 401 or 403 response for robots.txt makes it disallow the whole site, as the 1996 draft recommended (§3.1), where RFC 9309 treats any 4xx response as unavailable, permitting everything. `examples.py` checks that behavior on Python 3.11.0 by handing the parser those status codes without a network request; for the newest versions it was read from the source. The main-branch source also counts a wildcard rule's length by the path it matched, which can differ from Google's count, as described under "Matching rules".

A crawler that must follow the standard on an older Python needs another parser. The `protego` package (version 0.7.0, September 2026) describes itself as implementing "the parsing and URL matching rules of RFC 9309", and leaves fetching the file, status codes, redirects and caching to the caller (Protego, 2026). At the least, someone should read the target site's robots.txt to see whether rule order, wildcards or repeated groups arise in it.

## Terms used on this page

- **Politeness:** the practices that keep a crawler's cost acceptable to the servers it visits: one connection per host, waits between requests, and obeying robots.txt.
- **Ten-times rule:** waiting about ten times the duration of the last fetch from a host before contacting it again; with a multiple $k$, the crawler is connected to the host $1/(k+1)$ of the time.
- **Product token:** the name a crawler uses to find its group in robots.txt, which should also appear in its `User-Agent` header.
- **Group:** one or more `User-agent` lines followed by the rules that apply to those crawlers.
- **Rule:** an `Allow` or `Disallow` line with a path pattern, matched from the first character of the path.
- **Longest match:** RFC 9309's choice among matching rules: the most specific match wins, and an `Allow` wins a tie.
- **Unavailable and unreachable:** RFC 9309's names for a robots.txt request answered with a 4xx status (no rules apply) and one that fails with a 5xx status or a network error (everything is disallowed).

## Worked problems

Problem 3 is built on Manning, Raghavan and Schütze (2008, Exercise 20.3); the others are posed on this page's examples. The numbers of Problems 1 to 3 are checked in `examples.py` and `frontier_sim.py`.

**Problem 1 (share and rate).** A host answers in 0.25 seconds. Under the ten-times rule, how often can it be fetched and what share of its time does the crawler take? What multiple would hold the share to 5 percent?

Each cycle is one fetch and one wait: $0.25 + 10 \times 0.25 = 2.75$ seconds. A day has 86,400 seconds, so the host can be fetched $86{,}400 / 2.75 = 31{,}418$ times a day, rounded to the nearest whole fetch. The share is $0.25/2.75 = 1/11$, about 9.1 percent, as for every host.

With a wait of $k$ times the fetch, the cycle is $(k+1)d$ and the share is $d/((k+1)d) = 1/(k+1)$. A share of at most 5 percent needs $1/(k+1) \le 0.05$, that is, $k \ge 19$. With $k = 19$ the cycle is $20 \times 0.25 = 5$ seconds and the host is fetched $86{,}400/5 = 17{,}280$ times a day.

**Problem 2 (rules with wildcards).** A site's robots.txt has one group:

```
User-agent: *
Disallow: /search
Allow: /search/about
Disallow: /*.pdf$
Allow: /docs/
```

Under RFC 9309, which of these paths may a crawler fetch: `/search/about/team`, `/searching`, `/docs/manual.pdf`, `/docs/manual.pdf?download=1`, `/a/b/report.pdf`?

For each path, list the rules whose pattern matches it from the start of the path, with `*` standing for any run of characters and a final `$` requiring the path to end there. The longest pattern wins, counted here as Google counts it, by the length of the rule.

| Path | Rules that match (pattern length) | Result |
|---|---|---|
| `/search/about/team` | `Disallow: /search` (7), `Allow: /search/about` (13) | allowed |
| `/searching` | `Disallow: /search` (7) | disallowed |
| `/docs/manual.pdf` | `Disallow: /*.pdf$` (7), `Allow: /docs/` (6) | disallowed |
| `/docs/manual.pdf?download=1` | `Allow: /docs/` (6) | allowed |
| `/a/b/report.pdf` | `Disallow: /*.pdf$` (7) | disallowed |

Three rows deserve a remark. `/searching` is disallowed because `Disallow: /search` is a prefix of characters, not a directory, as in the `/otherwise.html` row of the example file's table. `/docs/manual.pdf` is disallowed although it lies under an allowed directory, because the wildcard rule is the longer pattern, 7 characters against 6; counted by the matched path instead, as the main-branch source of Python's parser counts, the wildcard rule matches all 16 characters of the path against the `Allow`'s 6, and the verdict is the same. The same file with a query string is allowed: the `$` requires the URL to end in `.pdf`, and with `?download=1` it no longer does, so only the `Allow` matches. A site that wants to block such URLs too would write `Disallow: /*.pdf` without the `$`.

**Problem 3 (hosts needed to keep a thread busy; after Exercise 20.3).** Manning, Raghavan and Schütze (2008, §20.2.3) give two rules of thumb, which their Exercise 20.3 calls "hard constants": a wait of ten times the last fetch, and about three back queues for each crawler thread, the second a recommendation of Mercator's designers. The exercise asks how the two are related. Under a simple model, find how many hosts one thread needs in rotation to stay busy, and what three hosts give it.

Take the model in which every fetch takes the same time $d$ and every host always has another URL waiting. After a fetch, a host is unavailable for $10d$, so each host can give a thread at most $d$ of work in every $11d$ of time. With $n$ hosts in rotation, the thread has at most $nd$ of work in every $11d$. It is therefore busy at most the fraction

$$\min\left(1, \frac{n}{11}\right)$$

of the time, and it reaches full use only with $n \ge 11$ hosts. A deterministic simulation of this model in `frontier_sim.py` (5,000 fetches) agrees to within 0.002: 0.091 for one host, 0.273 for three, 0.546 for six (against $6/11 = 0.545$), and 1 from eleven hosts on.

So the two constants are linked through the quantity $k + 1$, where $k$ is the wait multiple. A thread needs $k + 1$ hosts to stay busy on fetching alone, and raising the multiple raises the number of back queues each thread needs. In this model three back queues a thread would keep a thread fetching only $3/11 = 27$ percent of the time.

The model counts only the timed fetch as work, though. Croft, Metzler and Strohman (2010, §3.2.2) note that in a real crawler the politeness timer "would start immediately after the document was retrieved, since parsing and storing the document could take a long time". Suppose, then, that the thread also spends a time $c$ on each URL after fetching it (parsing, extracting links, checking for duplicates), while the host's wait runs. It handles one URL every $d + c$ seconds. Each host still offers one URL every $11d$, so the thread is kept busy by $11d/(d + c)$ hosts. Three hosts suffice when $d + c = 11d/3$, that is, when the other work on a URL takes $8/3 \approx 2.7$ times as long as the fetch. The simulation agrees: with $c = 8d/3$ and three hosts the thread is busy all of the time and fetching $3/11$ of it, and with $c = d$ it is busy only 0.546 of the time, against $6/11 = 0.545$.

The model shows that the two constants are consistent only if most of a thread's time goes to work other than fetching. It does not show that this is why Mercator's designers chose three. Manning, Raghavan and Schütze give both constants as rules of thumb and do not derive one from the other, and Olston and Najork (2010, §2.3.1) report both for Mercator ("typically three times as many queues as crawling threads", $k$ "typically 10") without relating them.

**Problem 4 (what the status code permits).** A crawler requests robots.txt from four hosts and receives status 404, 403, 503 and 200 with an empty file. What may it fetch from each under RFC 9309?

- **404:** everything. A 4xx status means the file is unavailable, and the crawler may access any resource.
- **403:** everything, by the same rule, since the RFC gives the whole 400–499 range as its example of unavailable and makes no exception within it. Python's parser departs from the RFC here and disallows the whole site, as the 1996 draft recommended, as described under "Pitfalls in Python's parser".
- **503:** nothing. A 5xx status means the file is unreachable, and the crawler must assume a complete disallow until it can read the file, or until the failure has lasted long enough (the RFC's example is 30 days) to fall back on a cached copy or treat the file as unavailable.
- **200, empty file:** everything. The file was read and contains no rule, so no path is disallowed. Koster's 1994 text gives the same answer: an empty file "will be treated as if it was not present".

## The server sets a polite crawler's pace and bounds

Politeness lets the server's own behavior and words set the crawler's limits. Waiting ten times the last fetch keeps a crawler connected to any host about one part in eleven of the time, and it slows the crawler when the server slows, with no signal needed; when the server does speak, through 429, 503 and `Retry-After`, the crawler backs off further. Under RFC 9309 the site's most specific rule wins, a 4xx answer means there are no rules, and silence, a 5xx response or no connection, is read as a complete disallow until the failure has lasted long enough, by the RFC's example 30 days, to fall back on a cached copy or no rules. A parser that misreads the words, as Python's did before 2026, breaks the bargain in both directions. The cost of all this falls on the crawler: a thread needs $k + 1$ hosts in rotation to stay busy, and in Croft, Metzler and Strohman's example a crawler fetching 100 pages a second needs 3,000 servers in its queue.

[[crawler-architecture|Crawler Architecture]] builds the frontier that enforces the waits across hundreds of threads while still fetching important pages first, with per-host back queues and a heap of due times. [[distributed-crawling|Distributed Crawling and Connectivity Servers]] assigns each host to one machine, which keeps each host's waits and robots.txt cache in one place. [[monitoring-websites|Monitoring Websites]] applies the same rules to the smallest crawler, a program that watches a few pages.

## References

- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, §3.2.2 (pp. 35–37) and Figure 3.3. Addison-Wesley. Authors' PDF edition (2015); page numbers follow it.
- Fielding, R., Nottingham, M., and Reschke, J. (Eds.) (2022). *HTTP Semantics*. RFC 9110, Internet Engineering Task Force, §§10.1.5, 10.2.3 and 15.6.4.
- Google Search Central (n.d.). *How Google interprets the robots.txt specification*. Google developer documentation. developers.google.com/search/docs/crawling-indexing/robots/robots_txt. Last updated 4 December 2026; accessed 21 December 2026.
- Heydon, A., and Najork, M. (1999). Mercator: A scalable, extensible Web crawler. *World Wide Web*, 2, 219–229.
- Koster, M. (1994). A standard for robot exclusion. robotstxt.org/orig.html (accessed 21 December 2026).
- Koster, M. (1996). *A method for web robots control*. Internet-Draft draft-koster-robots-00, Internet Engineering Task Force, 4 December 1996. robotstxt.org/norobots-rfc.txt (accessed 21 December 2026).
- Koster, M., Illyes, G., Zeller, H., and Sassman, L. (2022). *Robots Exclusion Protocol*. RFC 9309, Internet Engineering Task Force.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 20.1.1, 20.2.1, 20.2.3 and 20.5, and Exercise 20.3. Cambridge University Press. Quotations, section and exercise numbers follow the free online edition (2009).
- Nottingham, M., and Fielding, R. (2012). *Additional HTTP Status Codes*. RFC 6585, Internet Engineering Task Force, §4.
- Olston, C., and Najork, M. (2010). Web crawling. *Foundations and Trends in Information Retrieval*, 4(3), 175–246. §2.3.1 (pp. 186–188).
- Protego (2026). *Protego*, version 0.7.0. Project description on the Python Package Index, pypi.org/project/Protego (accessed 21 December 2026).
- Python Software Foundation (2026a). *Changelog*. Python documentation, the changelogs of 3.12, 3.13, 3.14 and 3.15 (docs.python.org/3.13/whatsnew/changelog.html and the like), accessed 21 December 2026. The entry for issue gh-138907 appears under 3.15.0 beta 1, 3.14.5 and 3.13.14, and the entry for gh-79638 under 3.15.0 beta 4, 3.14.7 and 3.13.15.
- Python Software Foundation (2026b). `Lib/urllib/robotparser.py`, CPython main branch. github.com/python/cpython (read 21 December 2026). The Python 3.11.0 version of the same file was also read, for its docstring.
