---
title: Crawler Architecture
summary: The modules of a web crawler and a URL's path through them, with Mercator's measured costs. DNS resolution, fetching and parsing, the content-seen test, URL normalization under RFC 3986, the URL filter and robots.txt, and duplicate URL elimination. The URL frontier, from one queue per thread to front queues for priority and per-host back queues for politeness, traced on nine URLs from four hosts. Crawl ordering by discovery, backlink count and PageRank, after Cho, Garcia-Molina and Page and Najork and Wiener, and focused crawling after Chakrabarti, van den Berg and Dom. A crawl of 900 pages of this site. Worked problems on normalization, finishing times and fingerprint collisions.
tags: information retrieval, web crawling, architecture
parent: web-crawling
---

A production web crawler divides the crawl loop into modules: the URL frontier, DNS resolution, fetching, parsing, a content-seen test per page, and a URL filter and duplicate URL elimination per link, which must be cheapest: in a crawl of this site on 21 December 2026, the 900 pages fetched held 57,309 links, and 48,763 led to URLs already seen. Mercator's frontier keeps priority in front queues and politeness in per-host back queues timed by a heap of due times. In a nine-URL trace on four hosts the thread was busy 39 percent of 6.2 seconds; a fourth back queue saved no time. Ordering policies set priorities: backlink counts, PageRank on the pages so far, or a topic classifier. Limits: small examples; most published measurements date from 1998 to 2001.

A crawler that is to fetch a billion pages in a month must download about 400 pages every second (Najork and Heydon, 2002, §1). Every page it fetches hands it more links to check. On this site, crawled on 21 December 2026, 900 pages held 57,309 links, about 64 a page, and 48,763 of them pointed to URLs the crawler had already seen. Each had to be checked anyway. Najork and Heydon (2002, §3.2) measured what that check costs when the set of seen URLs lives on disk. With a cache of popular URLs, one check in six still needed a disk seek of about 8 milliseconds, which allowed some 750 checks a second; at about 10 links a page, that "would limit the crawling rate to 75 downloads per second". Once the table on disk outgrew the operating system's file cache, the test for URLs already seen, not the downloading, set the pace (§3.2).

**Crawler architecture** is the division of the crawl loop into modules, each solving one problem: resolving host names, fetching, parsing, recognizing content and URLs already seen, filtering links, and choosing the next URL. The module that chooses is the **URL frontier**, the store of URLs discovered but not yet fetched, which decides both the order of the crawl and when each server may be contacted again. The division matters because each module waits on something different, a remote name server, a disk, a server's tolerance, and a crawler that fetches several hundred pages a second meets all of them at once. Manning, Raghavan and Schütze (2008, §20.2) follow the design of Mercator, a crawler "that has formed the basis of a number of research and commercial crawlers", and so does this page.

This page assumes the crawl loop and the toy web of [[what-a-web-crawler-does|What a Web Crawler Does]] and the ten-times wait and robots.txt rules of [[crawler-politeness|Politeness and robots.txt]]. It is the library's home of the crawler's modules, URL normalization, the URL-seen and content-seen tests, the Mercator frontier and its trace, crawl ordering policies and focused crawling, and the crawl of this site that the other pages on crawling reuse. It follows Manning, Raghavan and Schütze (2008, §§20.2.1–20.2.3), Heydon and Najork (1999), Najork and Heydon (2002) and Olston and Najork (2010, §§2 and 4). The frontier trace is computed by `tools/experiments/crawling/frontier_sim.py`, the toy-web orderings by `crawl_trace.py`, the normalization and fingerprint arithmetic by `examples.py`, and the site crawl by `sitecrawl.py`, all in that folder of the site repository. Times are rounded to 0.1 second, as the script prints them.

## The modules and the path of a URL

A crawler is built from seven modules, which Manning, Raghavan and Schütze (2008, §20.2.1, Figure 20.1) draw as one cycle:

1. **URL frontier.** Holds the URLs waiting to be fetched and decides which comes next.
2. **DNS resolution.** Converts the URL's host name to an IP address.
3. **Fetch.** Downloads the page with HTTP.
4. **Parse.** Extracts the text and the links.
5. **Content seen?** Checks whether this content has already been fetched under another URL.
6. **URL filter.** Applies the crawler's own rules, such as which domains and file types to fetch, to each extracted link; robots.txt is checked later, just before a fetch.
7. **Duplicate URL elimination.** Drops links already in the frontier or already fetched.

Links that survive enter the frontier, and the cycle repeats. Many threads run it at once, so that while one waits on a slow server, others are fetching: Mercator's worker threads were "typically numbering in the hundreds" (Heydon and Najork, 1999, §3.1), and Manning, Raghavan and Schütze describe anything from one thread to hundreds, in one process or spread over the machines of a distributed system. A further thread does the housekeeping. In Mercator it woke every 10 seconds by default to log statistics, decide whether to end the crawl, and write a checkpoint of the crawler's state to disk, "anywhere from 1 to 4 times per day", from which a failed crawl restarts (Najork and Heydon, 2002, §3).

{{figure: crawler-modules.svg | The modules of a crawler. A URL leaves the frontier, is resolved, fetched and parsed; the page's text goes to the indexer, and its links pass three tests before re-entering the frontier as new URLs. Notice that each test consults its own store (dashed): fingerprints of documents already fetched, cached robots.txt rules, and the set of URLs already seen.}}

**Example (which tests must be fastest).** Of the three tests, the URL filter and duplicate URL elimination have to be the fastest. The content test runs once per fetched page, but the other two run once per link, and a page has dozens of links. Most of those links lead somewhere the crawler has already been. In the crawl of this site described below, 48,763 of the 57,309 links found, 85 percent, pointed to URLs already seen. Much of the repetition is navigation: the home page, the library index, the contact page and the privacy page were each linked from all 899 other pages. Mercator's measurements show the same repetition on the open web. A cache of $2^{18}$ popular URLs answered 66.2 percent of its URL-seen tests, and a table of recently added URLs another 9.5 percent, so 75.7 percent never reached the disk (Heydon and Najork, 1999, §3.8, p. 223). Duplicate elimination discards most links, and only a small fraction ever reach the frontier.

### One link, followed through the modules

The modules are easier to understand on a single link than in the abstract. Suppose the crawler fetches `http://Example.COM:80/a/b.html` and the parser finds the link `../c.html#sec2` in it. Mercator's order is followed here: each link is made absolute, tested against the URL filter, then checked against the set of URLs seen (Heydon and Najork, 1999, §3.1).

1. **Normalization.** Resolved against the page, the link becomes `http://Example.COM:80/c.html#sec2`. Lowercasing the host, dropping the default port and dropping the fragment give `http://example.com/c.html`, as the first row of the table under URL normalization below shows.
2. **URL filter.** The crawler applies its own rules, for example that it stays within certain domains or fetches only some file types. If `example.com` is outside the crawl, the link is dropped here.
3. **Duplicate URL elimination.** The crawler computes a fingerprint of the normalized URL and looks it up in the set of URLs seen. If another page linked to the same URL earlier, the link is dropped.
4. **Frontier.** Otherwise the URL is added to the seen set and to the frontier, with a priority.
5. **Later, at fetch time.** When the frontier releases the URL, the crawler resolves `example.com`, probably from its DNS cache, since it fetched from that host recently. It checks the host's robots.txt rules, from its robots.txt cache, and fetches the page. If the page's content fingerprint matches one already stored, the page is not indexed and its links are not followed.

Each step in that walk is a module with its own problem. A URL meets them in this order: DNS, fetch and parse, the content test, then, for each link, normalization, the URL filter and duplicate elimination.

### DNS resolution

Every new host requires a DNS lookup, and a lookup can be slow: the name server first asked may have to ask others, so a lookup may take "seconds and sometimes even longer" (Manning, Raghavan and Schütze, 2008, §20.2.2). Najork and Heydon (2002, §3.3) give "seconds or even tens of seconds". The obvious remedy, a cache of recent lookups, was "only partially effective" for Mercator (Heydon and Najork, 1999, §3.7). The deeper trouble was that the lookup functions in Java and in the usual Unix library were synchronized, so "only one DNS request on an uncached name could be outstanding at once", and every other thread needing a new host waited behind it. Mercator's designers wrote their own resolver, which sends many requests to a local name server in parallel. Before the change, DNS lookups took 87 percent of each thread's elapsed time; after it, 25 percent, almost all of it spent waiting for remote servers rather than computing (Heydon and Najork, 1999, §3.7, p. 223). The 2001 report of the same crawler gives 70 and 14 percent (Najork and Heydon, 2002, §3.3, p. 14).

Manning, Raghavan and Schütze (2008, §20.2.2) describe the same remedy: a resolver built into the crawler, in which a thread sends its request and waits for a set time, retrying with longer waits; Mercator's designers recommend on the order of five attempts; Mercator's waits started at one second and ended at roughly 90, because some host names take tens of seconds to resolve. They add that obeying politeness limits the cache's hit rate, without saying by how much. Mercator made its own bottleneck worse, as its designers note, because it also used DNS to put host names in canonical form before testing whether a URL had been seen (Heydon and Najork, 1999, §3.7).

### Fetching and parsing

The fetcher sends an HTTP request and handles what comes back: redirects, errors, timeouts, and responses of unwanted type or size. Each of these needs a limit set in advance. Mercator's first fetcher used Java's standard HTTP support, which allowed no timeout, so "a malicious Web server could cause a worker thread to hang indefinitely"; its replacement gave up on a request after one minute (Heydon and Najork, 1999, §3.3). The fetched document went into a per-thread buffer that held up to 64 KB in memory and spilled larger documents to a file capped by default at 1 MB, "as a safeguard against malicious Web servers that might return documents of unbounded size" (§3.4). Manning, Raghavan and Schütze (2008, §20.2.1) describe the same step as writing the fetched page "into a temporary store, where a number of operations are performed on it".

What happens next depends on the document's type. Mercator read the content type from the response and passed the document to the processing modules configured for that type: a link extractor for `text/html`, a statistics module for GIF images, and so on (Heydon and Najork, 1999, §3.1). It fetched documents of every type (Heydon and Najork, 1999, §6.1). In its May 1999 crawl, 69.2 percent of the roughly 60 million distinct documents downloaded were HTML, 17.9 percent GIF images and 8.1 percent JPEG images (§6.2, Table 3). A crawler that wants only HTML can read the `Content-Type` header, which arrives before the body, and close the connection without downloading the rest; the crawl of this site below shows a crawler that reads the type only after the whole response has arrived.

The parser then extracts the text for the indexer and the targets of the page's links, together with their anchor text, which the indexer also uses (Manning, Raghavan and Schütze, 2008, §20.2.1). Pages arrive with malformed markup and mislabeled encodings, so the parser has to accept what a strict one would reject; [[document-delineation|From Bytes to Documents]] describes what can go wrong in turning a response into text.

### The content-seen test

Much of the web is copied: the same document is served under several URLs, and whole sites are mirrored on other servers. If a page's content has been fetched before under another URL, there is no point indexing it again or following its links. The crawler computes a **fingerprint** of each page's content, a short hash, and checks it against the fingerprints of pages already fetched. Mercator stored a 64-bit fingerprint per document, computed by Rabin's method, which offers "provably strong probabilistic guarantees" against two different documents sharing one (Heydon and Najork, 1999, §3.5). In its eight-day crawl of May 1999, 8.5 percent of the successful downloads were duplicates by this test, and its designers note that without the test the crawler would also have followed the duplicates' links, which tend to lead to further duplicates (§5.1, §6.2).

The test is harder to make fast than it looks. Heydon and Najork (1999, §3.5) found "very little locality" in the stream of document fingerprints, so a cache of recent ones helps little. They kept a small table in memory and a large sorted file on disk, searched by an index of the file so that each lookup costs at most one disk seek. Exact fingerprints catch only identical copies. [[near-duplicate-detection|Near-Duplicate Detection]] covers shingling, which also catches copies that differ slightly, and Manning, Raghavan and Schütze (2008, §20.2.1) mention it as the more sophisticated form of this test.

### URL normalization

The content test catches copies after they are fetched. Normalization tries to avoid fetching them at all. Before a link can be checked for duplicates it must be reduced to a canonical form, since many strings name the same page. The URL standard, RFC 3986, names the transformations that preserve what a URL identifies:

- resolve relative links against the URL of the page they appear on, removing the `.` and `..` segments (Berners-Lee, Fielding and Masinter, 2005, §5.2);
- lowercase the scheme and host, which are case-insensitive (§6.2.2.1);
- remove the port when it is the default for the scheme (80 for `http`, 443 for `https`), and give an empty path the value `/` (§6.2.3);
- remove the fragment, which "is separated from the rest of the URI prior to a dereference" and so is never sent to the server (§3.5).

The standard also allows decoding percent-encoded characters that need no encoding, such as `%7E` for `~` (§§2.3–2.4 and 6.2.2.2); the crawl script of this site, `sitecrawl.py`, does not. Mercator handled the default port the other way round, inserting it where it was missing (Heydon and Najork, 1999, §5.1). Either choice gives one form per URL.

| Link found | On page | Normalized |
|---|---|---|
| `../c.html#sec2` | `http://Example.COM:80/a/b.html` | `http://example.com/c.html` |
| `HTTPS://EXAMPLE.com:443/a/?q=1` | any | `https://example.com/a/?q=1` |
| `mailto:x@example.com` | any | not a web page; discarded |

Further steps are tempting but depend on the site. Removing a trailing slash, sorting query parameters, dropping session identifiers, or ignoring the case of the path can merge URLs that a particular server treats differently. RFC 3986 (§6.2.4) notes that web crawlers go further than the standard's rules, for instance treating `http://example.com/data` and `http://example.com/data/` as one after seeing the first redirect to the second, and limits such steps to cases where "equivalence is clearly indicated" by the server's behavior. Heydon and Najork (1999, §5.1) list four causes of aliases: host names for the same machine, omitted ports, alternative paths on one host, and copies on other hosts. Mercator merged host names by asking DNS for a canonical name, which they warn may be "too aggressive" for servers that host several domains at one address. The last two causes, they write, cannot be avoided before fetching, which is why the content-seen test is needed as well. A page can also name its own preferred URL with a `<link rel="canonical">` element, "the author's preferred version of a resource" (Ohye and Kupke, 2012, §1); the same standard warns that a site "could provide inaccurate or misleading information" in it (§7), so a crawler treats it as a hint.

### The URL filter and robots.txt

The **URL filter** discards links the crawler should not fetch by its own rules: other domains in a crawl restricted to one site, file types it cannot use, or URLs that are suspiciously long or deep. Mercator's filter was a user-supplied test, built from filters on domain, prefix and protocol combined by and, or and not (Heydon and Najork, 1999, §3.6).

Robots.txt rules need a cache: rather than fetch a host's file afresh for each of its URLs, the crawler keeps recently fetched files (Manning, Raghavan and Schütze, 2008, §20.2.1). Manning, Raghavan and Schütze (2008, §20.2.1) weigh where to apply them. Checking links as they are extracted would make the cache very effective, because "many of the links extracted from a page fall within the host from which the page was fetched". But a URL may wait in the frontier "for days or even weeks", and the host's robots.txt can change meanwhile, so they conclude that a crawler "must consequently perform robots-filtering immediately before attempting to fetch a web page". The cache still works there, since there is "sufficient locality even in the stream of URLs dequeued from the URL frontier". Mercator checked at fetch time, with a cache of $2^{18}$ hosts' rules (Heydon and Najork, 1999, §3.3). In its May 1999 crawl, 3,050,768 of the 76,732,515 URLs taken from the frontier, about 4 percent, were excluded by robots.txt and never requested, and fetching the robots.txt files themselves took 3,675,634 requests (§6.2, Table 1). RFC 9309 now limits how long a cached copy may be used: "Crawlers SHOULD NOT use the cached version for more than 24 hours", unless the file cannot be reached (Koster, Illyes, Zeller and Sassman, 2022, §2.4).

### Duplicate URL elimination

**Duplicate URL elimination** then checks each surviving link against the set of URLs already seen, whether still in the frontier or already fetched. Olston and Najork (2010, §2.3, p. 186) describe how virtually every modern web crawler splits its state into these two structures: the frontier of URLs to fetch, and the set of every URL discovered. On a large crawl the set holds billions of URLs, so it stores fixed-size fingerprints of URLs rather than the URLs themselves. Najork and Heydon (2002, §3.2) kept 8-byte fingerprints in memory, about 5 GB for a billion URLs, and to avoid that hardware cost moved the set to disk, where, with one check in six needing an 8-millisecond seek, the set would have limited the crawl to about 75 downloads a second (§3.2).

Two ideas made the disk version faster. The first uses the repetition among links. Mercator's in-memory caches, of popular URLs and of URLs recently added, answered three quarters of the tests (§3.8 of Heydon and Najork, 1999), and to make the remaining disk reads fall near each other, it built each URL's fingerprint with its high-order bits from a fingerprint of the host name alone. URLs on one host then sit close together on disk, and since links tend to point to the same host, successive lookups tend to read the same disk blocks. The second idea batches the work. Najork and Heydon (2002, §3.2) collected new URLs in memory and merged them, sorted, into the sorted file of fingerprints in one sequential pass, which ran at least twice as fast as the seek-limited version, though its throughput still fell over a long crawl, as each merge came to take longer than filling the next batch (§3.2). The price, Olston and Najork (2010, §2.3.2, p. 190) point out, is that a URL is known to be new only after its batch has been merged, so it reaches the frontier late, a delay they judge imperceptible except for the most urgent URLs.

The arithmetic shows why fingerprints are used. Ten billion URLs averaging 80 characters would take $10^{10} \times 80$ bytes, or 800 gigabytes, as strings. As 64-bit fingerprints they take $10^{10} \times 8$ bytes, or 80 gigabytes, a tenth of the size. The price of a fingerprint is a small chance that two different URLs share one, so that the second is wrongly taken as seen and never fetched. Problem 3 below computes that chance. The Internet Archive's crawler used a Bloom filter instead, a bit array that answers "seen" for every URL added and, with small probability, for some that were not; Heydon and Najork (1999, §3.8) point out that each such false answer means "the document will never be downloaded".

## The URL frontier

Every module so far handles one URL at a time. The frontier is where the crawler decides which URL comes next, and it has two jobs that pull against each other, which Manning, Raghavan and Schütze (2008, §20.2.3) state as goals: to crawl high-priority pages first, and to ensure that "only one connection is open at a time to any host" and that "a waiting time of a few seconds occurs between successive requests to a host".

A single first-in, first-out queue does both badly. Most links point to the same host: about 80 percent of the links on an average page, Najork and Wiener (2001, §3) state. A queue in discovery order therefore holds runs of URLs from one host, and threads taking URLs from its head would send many requests to that host at once (Najork and Heydon, 2002, §3.1). Mercator's first frontier answered with one queue per thread: each new URL went to the queue chosen by its host name, so at most one thread ever contacted a given server (Heydon and Najork, 1999, §3.2). Its designers later called this the "weak politeness guarantee", and it did not satisfy everyone. After several crawls of tens of millions of documents each, "we received a handful of complaints from various web server administrators", because one thread could still send a host a stream of requests "without any pauses between them" (Najork and Heydon, 2002, §3.1, pp. 8–9). The fixed assignment had a cost of its own. On an intranet, with few hosts, several hosts could land on one thread while other threads sat idle, and Mercator needed a second frontier that assigned hosts to threads as they freed up (Heydon and Najork, 1999, §4.2).

The frontier that replaced them separates the two jobs into two sets of queues (Najork and Heydon, 2002, §3.1; Manning, Raghavan and Schütze, 2008, §20.2.3):

- **Front queues handle priority.** A prioritizer gives each new URL a priority from 1 to $F$ and appends it to the front queue for that priority. Manning, Raghavan and Schütze base the priority on the URL's fetch history, such as how often its page has changed between crawls, and on explicit rules, such as giving news services the highest priority. When a back queue needs refilling, a selector takes a URL from a front queue, a choice "biased (usually by a random process) towards queues of higher priority".
- **Back queues handle politeness.** Each back queue holds URLs from a single host and is never empty while the crawl runs; a table records which host each queue serves. URLs taken from the front queues are routed to the back queue of their host, and when a back queue empties it is refilled with a URL for a host that has none.
- **A heap schedules the hosts.** Each back queue has an entry in a heap, keyed by the earliest time its host may be contacted again. A thread takes the back queue at the top of the heap and waits if that time has not yet come. It fetches one URL and puts the queue back with a new time, for example the current time plus ten times the fetch just made, the rule of [[crawler-politeness|Politeness and robots.txt]].

With this design, priority decides which URLs reach the back queues and politeness decides when each host is visited. The front queues are a few first-in, first-out queues, one per priority level, rather than one queue sorted by priority. Olston and Najork (2010, §2.3.1, pp. 188–189) give the reason: a frontier too large for memory lives on disk, and each of a disk-based heap's $\log n$ element accesses per insertion may cost a seek, limiting it to "a few hundred insertions per second", so they propose instead discretizing priorities into a fixed number of levels with a first-in, first-out queue for each. Mercator kept the bulk of each such queue on disk and only a fixed number of the URLs at its head and tail in memory (Najork and Heydon, 2002, §3.1, p. 11). In production Mercator used "3 times as many back-end queues as crawling threads" and waited 10 times the last download before contacting a host again, values its designers found "sufficient to keep all threads busy and to keep the rate of complaints to a bare minimum" (Najork and Heydon, 2002, §3.1, pp. 9–11). Manning, Raghavan and Schütze (2008, §20.2.3) pass both on as rules of thumb, and [[crawler-politeness|Politeness and robots.txt]] works out how the two numbers bear on each other.

### A frontier traced step by step

The rules are easier to follow on a small example, with every time computed. The frontier below has two front queues, three back queues, and one crawler thread. Nine URLs on four hosts have arrived with priorities:

- high priority, in front queue 1: `a.com/1`, `b.org/1`, `a.com/2`, `c.net/1` and `a.com/3`;
- low priority, in front queue 2: `d.edu/1`, `b.org/2`, `c.net/2` and `d.edu/2`.

The real selector chooses at random with a bias toward high priority. To make the trace repeatable, this one takes from the front queues in the fixed pattern 1, 1, 2, 1, 1, 2, and so on, skipping a queue that is empty. Each host answers in a fixed time: 0.2 seconds for `a.com`, 0.5 for `b.org`, 0.1 for `c.net` and 0.3 for `d.edu`. After each fetch the host may not be contacted again for 10 times that long.

At the start, each empty back queue is filled. Back queue 1 takes the first URL selected, `a.com/1`, and is assigned the host `a.com`. Back queue 2 takes `b.org/1`. The third selection comes from front queue 2, `d.edu/1`, and back queue 3 is assigned `d.edu`. All three are available at time 0.

{{figure: mercator-frontier.svg | The example frontier at time 0. Front queues order URLs by priority; the router sends each URL to the back queue of its host; the heap holds the earliest time each back queue's host may be contacted. Notice that the thread never looks at the front queues directly: it always serves the back queue at the top of the heap.}}

The thread then repeats four steps:

1. Take the back queue with the earliest time from the heap, the lower queue number on a tie.
2. Wait for that time if necessary.
3. Fetch one URL.
4. Put the queue back with its next allowed time.

When a queue empties, it is refilled from the front queues. A URL for a host that already has a back queue is appended to that queue, and the first URL for a new host claims the empty queue. A refilled queue for a host fetched before must still wait out that host's delay. The table gives each fetch, the back queue it came from, and the earliest time the same host may be contacted again.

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

The trace shows the delay rule holding exactly. Every host is contacted when its delay allows and never sooner: `a.com` at 0.0, 2.2 and 4.4, two seconds after each 0.2-second fetch ends. Priority shows in the order: the high-priority `a.com` and `b.org` URLs reached the back queues first. The cost of politeness shows too. The thread was busy for 2.4 of the 6.2 seconds, 39 percent, because with only four hosts it often had nothing it was allowed to fetch.

**Example (a fourth back queue).** The thread sat idle for more than half the nine-URL crawl, yet giving the frontier a fourth back queue, one for each host, does not make it finish sooner. Run with four back queues, the same nine URLs still take 6.2 seconds, with the thread busy 39 percent of the time, as with three or two; only with a single back queue does the crawl take longer, 6.8 seconds. The fetches themselves take 2.4 seconds whatever the queues, and the crawl cannot end before `b.org`'s second fetch, which must wait 5 seconds after its first. Back queues help only when there are more hosts with URLs waiting than queues to hold them; here every host already has one from step 5 on. On this example the remedy for idle time is more hosts, not more queues. Najork and Heydon (2002, §3.1) state the general version: "The larger the degree of rate-limiting, the more back-end queues are required to keep all the crawling threads busy." Mercator's intranet frontier reached the same point from the other side: it could keep every thread busy only "so long as the number of different hosts in the frontier is at least the number of worker threads" (Heydon and Najork, 1999, §4.2).

{{demo: mercator-frontier | Step the example frontier one fetch at a time. Each row shows a queue's contents; the heap lists back queues by the time their host may next be contacted. Changing the wait after a fetch shows how the delay rule, not the priority, sets the pace of the crawl.}}

The trace and the runs with one to four back queues are produced by `tools/experiments/crawling/frontier_sim.py` in the site repository. The demo implements the same rules.

## Choosing the order

The trace began with priorities already attached to the nine URLs. They come from an **ordering policy**: a rule that scores a URL before its page has been fetched, from whatever the crawl knows so far.

Manning, Raghavan and Schütze (2008, §20.2.3) name two ingredients. The priority of a page should depend on its change rate and on its quality together, because "a large number of spam pages change completely on every fetch". For a page fetched before, the change rate comes from its fetch history, as [[crawl-freshness|Freshness and Recrawling]] describes; in one Mercator configuration, the priority of a document that did not change from one download to the next fell over time, so it was fetched less often than pages that changed (Najork and Heydon, 2002, §3). Quality is the hard part, since the crawler must judge a page it has not yet seen.

### Ordering by links seen so far

The evidence available before a fetch is the set of links that already point to the URL. Cho, Garcia-Molina and Page (1998, §§2–4) separated two things. An **importance metric** says which pages the crawl is meant to collect first, such as pages with many links to them on the whole web. An **ordering metric** is what the crawler can compute from the pages fetched so far and uses to pick the next URL. They crawled about 225,000 pages of Stanford University's web once, then ran simulated crawls over that copy, from the university's home page, which reaches 179,000 of the pages (§5.2, §6). They compared three ordering metrics:

- **breadth-first**, the order of discovery;
- **backlink count**, the number of links to the URL found so far;
- **PageRank**, the link-based score that [[pagerank|PageRank]] defines, computed on the part of the graph crawled so far.

With importance defined as having at least 100 backlinks, which made 1,400 of the 179,000 pages (0.8 percent) important, ordering by PageRank reached the important pages faster than ordering by backlink count. The authors call the result "rather counter-intuitive", since the backlink ordering measures the very quantity that defined importance (§6). Tracing the crawls, they found the backlink crawler behaving like a depth-first one: early in a crawl, the counts are biased by the starting point, so it fetched pages in a tightly interlinked cluster near the start, whose members linked to one another, before pages that were important on the whole web. They name the bias directly: the crawler "tries getting locally hot pages instead of globally hot pages". On a smaller site, the 1,100 pages of one research group's server, every ordering at times did worse than a random one in the run they show, with importance defined as at least 5 backlinks (§6).

Najork and Wiener (2001) tested breadth-first order at a much larger scale: a 58-day crawl that returned 328 million distinct HTML pages from more than 7 million hosts (§3). Measured by PageRank on the final graph, scaled so that the average page scores 1, the pages fetched on the first day averaged 7.04 and those on the second day 2.07, and the average kept falling through the crawl (§4). They argue that breadth-first order is the better trade-off in practice: computing PageRank over their graph of 351 million pages took more than a day, so steering a crawl by PageRank "would require multiple such computations over larger and larger graphs" and is "essentially infeasible in real time" (§5). Their explanation of why breadth-first order works, that important pages have links from many hosts which any crawl finds early, they offer as a speculation. Olston and Najork (2010, §4.1, pp. 206–207) summarize the published comparisons, judged by how early a crawl collects high-PageRank pages: ordering by PageRank does well throughout; breadth-first, started from high-PageRank seeds, does well early but less well later; and the studies disagree on ordering by in-link count, which Cho and colleagues found almost as good as PageRank and a 2005 study of the Chilean and Greek webs found very poor, a result its authors attribute to the ordering chasing highly linked pages too greedily.

**Example (backlink ordering on the toy web).** On the toy web of [[what-a-web-crawler-does|What a Web Crawler Does]], ordering the frontier by backlink count changes one step. The rule is to fetch next the URL that the pages fetched so far link to most often, and on a tie the URL discovered first. The first five fetches are the same as in breadth-first order, because every waiting URL has one known in-link: the university's home, courses and news pages, the library's home page, and the course page that the course list links to. At that point the frontier holds `cal.org/?m=1` and `lib.org/catalog`. Breadth-first order takes the calendar page, which was discovered first. But the catalog now has two known in-links, from the library's home page and from the course page, against one for the calendar page, so backlink order takes the catalog. All six real pages are fetched in six steps instead of seven, and the calendar comes after them. On this web the count of in-links puts the catalog ahead of the first page of the trap.

### Focused crawling

A crawler that wants pages on one subject, and not the whole web, scores a URL by how likely its page is to be on the subject. Such crawlers rest on a property of links: pages on a subject tend to link to other pages on it, directly or through short chains. Olston and Najork (2010, §4.2.1, pp. 209–210) count three generations of them. The first explored a fixed depth around every page judged relevant. The second, which includes the similarity-based crawlers of Cho, Garcia-Molina and Page (1998, §7), ranked each unfetched URL by its anchor text and the words in the URL itself. Cho and colleagues observed the property at work: their breadth-first crawler collected pages about computers better than their link-based orderings did, because "if a page has a high IS(P) value, then its children are likely to have a higher IS(P) value too", where IS(P) is a page's similarity to the topic.

The third generation began with Chakrabarti, van den Berg and Dom (1999), who describe what they call a **focused crawler**. It is guided by two programs. A **classifier**, trained on example pages placed in a taxonomy of topics, estimates the relevance of every fetched page. A **distiller** finds hubs, pages that link to many relevant pages, which are good places to continue from (§3.2). The classifier steers the frontier by one of two rules (§3.1):

- the **hard focus rule** follows the links of a page only if the page is classified into a wanted topic, and otherwise prunes the crawl there;
- the **soft focus rule** prunes nothing, and gives each link found on a page a priority equal to that page's estimated relevance.

They judge a focused crawl by its **harvest ratio**, the fraction of fetched pages that are relevant, measured with their own classifier; they argue that this is sound because it evaluates the crawling heuristic "that neighbors of highly relevant pages tend to be relevant", not the classifier (§4.2). On bicycling and HIV/AIDS, started from the same few dozen relevant pages, an unfocused crawl, fetching in pseudo-random order, was "completely lost within the next hundred page fetches", while the hard-focused crawls found relevant pages in, on average, "between a third and half of all page fetches" over the first several thousand, with the soft-focused crawls doing about as well (§4.2). The method has a limit the authors met themselves: a crawl for mutual funds that rejected pages about investment in general stalled, because the two topics' pages were "so intimately mixed" that one could not be crawled without the other (§4.1).

**Example (hard focus on the toy web).** Under the hard focus rule the toy crawl needs no host limit to escape the calendar. Suppose the classifier judges every page of `uni.edu` and `lib.org` relevant and every page of `cal.org` irrelevant. The crawl fetches the six real pages and then `cal.org/?m=1`, which the relevant news page links to. That page is classified irrelevant, so its links are not followed, and the crawl ends after 7 fetches with an empty frontier. The quota of four, by comparison, fetched four calendar pages. A focused crawler still pays one fetch for each irrelevant page that a relevant page links to, since a page can be classified only after it has been fetched. The rule also has the opposite cost, which this toy web does not show: a relevant page reachable only through an irrelevant one is never fetched. Olston and Najork (2010, §4.2.1.1) call this the question of greediness, and Chakrabarti and colleagues report that, for cycling, soft focusing appeared to "tunnel through" mediocre pages to slightly better ones (§4.2).

Both examples are computed by `tools/experiments/crawling/crawl_trace.py`.

## A crawl of this site

The frontier trace used made-up hosts and timings. The same steps can be watched on real pages. On 21 December 2026, `sitecrawl.py` was run against a copy of this site at commit `a436370c`, served on the local machine and never against an outside server, when the site had 895 library pages. The counts below come from that run's dated record, the script's output for that commit. The crawl used:

- a first-in, first-out frontier, seeded with the home page;
- the URL normalization above;
- robots.txt checking, applied as each URL leaves the frontier;
- a 0.1-second delay between requests;
- a restriction to the site's own host.

| Measure | Value |
|---|---|
| Pages requested and parsed (all answered 200, all HTML) | 900 |
| URLs skipped as disallowed by robots.txt | 3,220 |
| Links found in parsed pages | 57,309 |
| Links to other hosts, not followed | 4,426 |
| Links that are not `http` or `https` | 1 |
| Links to URLs already seen | 48,763 |
| Distinct links between fetched pages | 22,563 |
| Time taken | 112.1 seconds (115.2 on the recorded rerun) |

A link is counted each time it occurs, so a page that links to the home page twice adds two. The remaining 4,119 links each brought a new URL to the frontier, and with the home page those 4,120 URLs are exactly the 900 pages fetched and the 3,220 skipped: every URL the crawl discovered on the site's host was fetched or refused. The 900 page requests, each at least 0.1 second after the one before, needed at least 89.9 seconds of enforced delay, and the crawl took 112.1 (115.2 when rerun for the record).

Starting from the home page, the crawl reached 5 pages at depth 1, 62 at depth 2, 616 at depth 3, and 216 at depth 4, so every page it reached is within four links of the home page. Most links led back to pages already seen, which is the case for making duplicate URL elimination fast. Navigation accounts for much of it: four pages, the home page, the library index, the contact page and the privacy page, were each linked from all 899 other pages. The 22,563 distinct links between fetched pages give each page 25.1 distinct links to other pages of the site on average.

The robots.txt request returned 200. At that commit the site's file disallowed search results, API calls and bulk downloads, and among its rules was `Disallow: /bibliography?`, meant for the bibliography's filtered and paged listings, since each work had its own page (`app/crawlers.py` at `a436370c`). Under RFC 9309 a rule matches a URL when the URL's path, with its query, begins with the rule's characters (Koster, Illyes, Zeller and Sassman, 2022, §2.2.2), so that rule matched `/bibliography?page=2` and not `/bibliography/` followed by a work's id. The script relied on the robots.txt parser of Python 3.11.0, which passes each rule's path through a URL parser before matching. That step drops a question mark with nothing after it, so the parser read the rule as `Disallow: /bibliography`, which disallowed the bibliography's index and every work page; parsing the rules of that commit with that version shows it, and `tools/experiments/crawling/examples.py` checks that reading. At that commit the bibliography listed 3,219 works (`app/content/bibliography/ids.lock.json`), and with its index page that makes 3,220, the number of URLs skipped. By the site's reading, the skipped URLs were the bibliography pages that the site meant crawlers to fetch; the dated record of the crawl (`tools/experiments/crawling/sitecrawl-2026-12-21.json`, from a rerun at the same commit that reproduced every count) lists them, and `sitecrawl.py --check` matches each skipped work page against the works in that lock file. [[crawler-politeness|Politeness and robots.txt]] describes how Python's parser departed from RFC 9309 and when it changed. For comparison, robots.txt kept Mercator from about 4 percent of the URLs it took from its frontier in May 1999 (Heydon and Najork, 1999, §6.2); in this crawl the parser's reading of one rule kept the crawler from more than three quarters of the URLs it found.

The script also shows the fetch-time choice described under Fetching and parsing. It decides whether to parse a response from its `Content-Type` header, but only after the whole response has been downloaded. In this crawl all 900 responses were HTML, so the order cost nothing; on a site that links to large files of other types, a crawler that wants only HTML would download them in full before discarding them.

[[near-duplicate-detection|Near-Duplicate Detection]] tests the same crawl's pages for copies; by their full-text fingerprints, no two of the 900 were identical. The script is `tools/experiments/crawling/sitecrawl.py` in the site repository.

## Terms used on this page

- **URL frontier**: the store of URLs discovered but not yet fetched; it decides which URL is fetched next and when each host may be contacted again.
- **Fingerprint**: a short hash of a page's content or of a URL; equal fingerprints mean, with high probability, equal content or equal URLs.
- **Content-seen test**: the check of a fetched page's content fingerprint against those of pages already fetched.
- **Duplicate URL elimination (URL-seen test)**: the check of a normalized URL against the set of every URL already discovered.
- **URL normalization**: reducing the different strings that name one resource to a single canonical form.
- **URL filter**: the crawler's own rules for which links to fetch, such as domains and file types.
- **Front queue, back queue**: in the Mercator frontier, front queues hold URLs by priority level; each back queue holds URLs of one host and is served only when that host may be contacted.
- **Ordering policy (ordering metric)**: a rule that scores a URL from what the crawl has seen so far, to decide which URL to fetch next.
- **Importance metric**: the measure of which pages the crawl is meant to collect first, against which an ordering policy is judged.
- **Focused crawler**: a crawler that orders or prunes its frontier by the estimated relevance of pages to a topic.
- **Hard and soft focus rules**: pruning the links of pages judged irrelevant, or keeping all links with the linking page's relevance as their priority.
- **Harvest ratio**: the fraction of fetched pages that are relevant.

## Worked problems

The exercises that Manning, Raghavan and Schütze (2008) set on their §20.2 concern distributed crawling and the frontier's rules of thumb, which [[distributed-crawling|Distributed Crawling and Connectivity Servers]] and [[crawler-politeness|Politeness and robots.txt]] take up. The problems here are the site's own, posed on this page's examples: the normalization rules, the set of URLs seen, and the nine-URL frontier. The numbers are checked in `examples.py` and `frontier_sim.py`.

**Problem 1 (normalizing links).** Normalize each link by the safe steps: (a) `../sport/index.html#top` found on `https://News.Example.ORG:443/world/`; (b) `/x?id=7#frag` found on `http://example.com/a/b/c.html`; (c) `b.html` found on `http://example.com:8080/a/`; (d) `HTTP://EXAMPLE.COM:80` found on `https://example.com/a/b.html`; (e) `javascript:void(0)` found on the same page.

(a) `https://news.example.org/sport/index.html`. Resolving `..` against the directory `/world/` gives `/sport/index.html`. The host is lowercased, port 443 is the default for `https` and is removed, and the fragment is dropped.

(b) `http://example.com/x?id=7`. A link that starts with `/` replaces the whole path. The query is kept, because it is sent to the server, and the fragment is dropped.

(c) `http://example.com:8080/a/b.html`. The link is resolved against the directory `/a/`. Port 8080 is not the default for `http`, so it stays: a different port is a different server.

(d) `http://example.com/`. The link is absolute, so the page it was found on contributes nothing. Scheme and host are lowercased, port 80 is the default for `http`, and the empty path becomes `/`. The result keeps the scheme `http` and is therefore a different URL from `https://example.com/`. Whether the two serve the same page is the server's business.

(e) Discarded. The scheme is not `http` or `https`, so the link does not name a web page, like the `mailto:` link in the table under URL normalization.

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

## Links are local, and a crawler is built around them

A production crawler is the crawl loop divided into modules, and most of the divisions answer one property of links, which this page draws together from its sources: links are local. They point to pages already seen, to the same host, and to pages on the same subject. Repetition is why the per-link tests must be the cheapest and why they can be: 85 percent of the links on this site led to URLs already seen, and Mercator's in-memory caches answered three quarters of its tests. Host locality is why a queue in discovery order is impolite and a frontier needs a back queue per host, why a robots.txt cache pays even at fetch time, and why Mercator put the host in the high bits of each URL's fingerprint. Topical locality is what a focused crawler bets on. Where a stream has no locality, the design has to work without it: the stream of document fingerprints showed little, so Mercator searched them on disk with little help from caching, and the nine-URL trace, with only four hosts behind its URLs, left the thread idle 61 percent of the time with two, three or four back queues. Locality can also mislead: early in a crawl, backlink counts point to locally dense clusters rather than to pages important on the whole web, and a hard-focused crawler never crosses an irrelevant page to reach a relevant one.

Several pages take the subject further. [[near-duplicate-detection|Near-Duplicate Detection]] strengthens the content-seen test so that it recognizes pages that are nearly, not exactly, the same, among billions, without comparing every pair. [[crawl-freshness|Freshness and Recrawling]] works out how often to revisit each page when the budget of fetches is fixed, the change rate that feeds the frontier's priorities. [[distributed-crawling|Distributed Crawling and Connectivity Servers]] divides the crawl among machines by host, which host locality makes cheap. [[pagerank|PageRank]] defines the link score used here as an ordering policy, and [[crawler-politeness|Politeness and robots.txt]] gives the waits and the robots.txt rules that the back queues enforce.

## References

- Berners-Lee, T., Fielding, R., and Masinter, L. (2005). *Uniform Resource Identifier (URI): Generic Syntax*. RFC 3986, Internet Engineering Task Force.
- Chakrabarti, S., van den Berg, M., and Dom, B. (1999). Focused crawling: A new approach to topic-specific Web resource discovery. *Computer Networks*, 31(11–16), 1623–1640.
- Cho, J., Garcia-Molina, H., and Page, L. (1998). Efficient crawling through URL ordering. *Computer Networks and ISDN Systems*, 30(1–7), 161–172. Consulted in the version published in the proceedings of the Seventh International World Wide Web Conference (WWW7), whose section numbers this page follows.
- Heydon, A., and Najork, M. (1999). Mercator: A scalable, extensible web crawler. *World Wide Web*, 2(4), 219–229.
- Koster, M., Illyes, G., Zeller, H., and Sassman, L. (2022). *Robots Exclusion Protocol*. RFC 9309, Internet Engineering Task Force.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 20.2, 20.2.1, 20.2.2 and 20.2.3. Cambridge University Press. Quotations follow the free online edition.
- Najork, M., and Heydon, A. (2002). High-performance web crawling. In J. Abello, P. M. Pardalos, and M. G. C. Resende (Eds.), *Handbook of Massive Data Sets*, 25–45. Kluwer Academic Publishers. Consulted as Compaq SRC Research Report 173 (26 September 2001); section and page numbers on this page follow the report.
- Najork, M., and Wiener, J. L. (2001). Breadth-first search crawling yields high-quality pages. In *Proceedings of the Tenth International World Wide Web Conference (WWW10)*, 114–118.
- Ohye, M., and Kupke, J. (2012). *The Canonical Link Relation*. RFC 6596, Internet Engineering Task Force.
- Olston, C., and Najork, M. (2010). Web crawling. *Foundations and Trends in Information Retrieval*, 4(3), 175–246.
