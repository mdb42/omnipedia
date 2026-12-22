---
title: Distributed Crawling and Connectivity Servers
summary: Crawling the web with many machines, and storing the link graph the crawl finds. Why one machine is too slow; hosts assigned to crawler nodes by modular and by consistent hashing, with the fraction of hosts that moves when a node joins derived and simulated; links sent between nodes, batched and filtered; content fingerprints partitioned by value; the hand-off to a distributed index. Then connectivity servers, which answer in-link and out-link queries from memory, and the compression of their lists by locality, gaps and references to similar lists, from 32-bit identifiers to about 3 bits a link. Worked problems on host assignment, the host splitter, reference encoding and gap encoding.
tags: information retrieval, web crawling, distributed systems, link analysis
parent: web-crawling
---

A distributed crawler gives each host to one node, keeping politeness and caches local; nodes forward one another's links and partition content fingerprints by value, since copies cross hosts. Modular hashing over $n$ nodes moves $n/(n+1)$ of hosts when a node joins; consistent hashing moves an expected $1/(n+1)$, the minimum for an equal share. On 100,000 synthetic hosts the busiest of 4 nodes held 2.10 times an even share of hosts with one ring point per node, 1.08 with 100 (medians, 30 placements). Connectivity servers answer link queries from memory; locality, gaps and references to similar lists cut 32-bit identifiers to under 6 bits a link (2001), then about 3 (2004). Limits: hashing figures are simulated and count hosts, not pages; compression figures are the sources' own, from 2000–2001 crawls.

Fetching a billion pages in a month-long crawl takes several hundred fetches a second (Manning, Raghavan, and Schütze, 2008, §20.2), since $10^9$ pages in 30 days is 386 a second. Suppose one machine running the [[crawler-architecture|crawler architecture]] sustains 300 fetches a second. Fetching ten billion pages once would then take 386 days, about a year, and a search engine must also revisit pages to keep them [[crawl-freshness|fresh]]. The crawl has to be divided among many machines, and the division decides what the machines must tell each other. Each machine takes the pages of a fixed set of hosts, and the machines exchange the links and the content fingerprints that belong to one another.

A **distributed crawler** runs the crawl loop on many machines, called nodes, possibly in several data centers. The crawl also discovers the web's link graph, and a **connectivity server** stores that graph so that two questions can be answered quickly: which pages a given page links to, and which pages link to it.

This page assumes the modules of a crawler (the URL frontier, the URL filter, duplicate URL elimination and the content-seen test) from [[crawler-architecture|Crawler Architecture]], the per-host delay from [[crawler-politeness|Politeness and robots.txt]], and gap encoding and variable byte codes from [[index-compression|Index Compression]]. It is the home of host assignment by modular and consistent hashing, of what crawler nodes exchange, and of connectivity servers and the compression of the link graph. It follows Manning, Raghavan, and Schütze (2008, §§20.2.1, 20.3 and 20.4) and Croft, Metzler, and Strohman (2010, §3.2.7), with the original papers for parallel crawling, consistent hashing, UbiCrawler, the Connectivity Server, the Link Database and WebGraph. The hashing, gap-encoding and timing numbers are computed by `tools/experiments/crawling/host_assignment.py` in the site repository, and the measurements of this site by `sitecrawl.py` in the same folder.

## Why a large crawl needs many machines

A large crawl outgrows one machine in more ways than fetch rate. Croft, Metzler, and Strohman (2010, §3.2.7) give three reasons to spread it over many computers. A crawler placed near the sites it fetches sees higher throughput and lower latency, so it needs fewer open connections to fetch at a given rate. A crawler must check every new URL against every URL it has queued or fetched, and that lookup structure has to sit in memory to keep the crawl fast, so dividing the URLs divides the memory each machine needs. And parsing pages and fetching them take processor time and network bandwidth that one machine runs out of.

Manning, Raghavan, and Schütze (2008, §20.2.1) also mention placing nodes by geography, for example a node in Europe for European domains, but call it "not dependable for several reasons": packets do not always travel by the geographically shortest route, and a host's domain does not always say where the host is.

## Dividing the work by host

The natural unit of division is the **host**. Each crawler node is made responsible for a set of hosts, and it fetches every URL on those hosts and no others. Croft, Metzler, and Strohman (2010, §3.2.7) give two reasons for hashing the host rather than the whole URL.

- **[[crawler-politeness|Politeness]] stays local.** All requests to a host come from one node, which can enforce the delay between them without consulting the others.
- **Fewer links cross between nodes.** The authors "would expect" a site's pages to have many links to other pages on the same site, and those links stay with the node that found them.

Measurements support the second expectation in the collections where they were taken. In 40 million pages crawled for Stanford's WebBase in December 1999, an average page had 10 out-links, about 9 of them to pages on the same site (Cho and Garcia-Molina, 2002, §8). In the data behind the Link Database, its builders "found empirically that 80% of all links are local", pointing to the same host (Randall, Stata, Wickremesinghe, and Wiener, 2002, §3). The node that crawls a host can also keep that host's robots.txt rules and DNS result in its caches, the caches Manning, Raghavan, and Schütze (2008, §§20.2.1–20.2.2) describe for a crawler on one machine. Host assignment has a cost too: some hosts have more pages than others, so dividing by host can leave the work unevenly spread (Croft, Metzler, and Strohman, 2010, §3.2.7).

A simple assignment hashes the host name and takes the result modulo the number of nodes. Boldi, Codenotti, Santini, and Vigna (2002, §3) call this "a typical approach used in non-fault-tolerant distributed crawlers": it balances the load well, but when a node fails and the assignment is recomputed for the remaining nodes, most hosts get a different node, so "after a crash most pages will be stored by an agent that should not have fetched them, and they could mistakenly be re-fetched several times". Their crawler, UbiCrawler, used **consistent hashing** instead (Boldi et al., 2002, §3; 2004, abstract), under which a change in the set of nodes moves only the hosts that must move.

### Why modular hashing moves almost every host

Modular hashing reassigns most hosts whenever the number of nodes changes, because a host's remainder modulo one number says almost nothing about its remainder modulo another.

**Example (four nodes become five).** A crawl grows from 4 nodes to 5, with hosts assigned by hash modulo the number of nodes. To give the new node an equal share, a fifth of the hosts must move, but four fifths actually move. Suppose a host name hashes to the integer $h$. The host stays where it was only if $h \bmod 4 = h \bmod 5$. Both remainders are determined by $h \bmod 20$, and of the 20 possible values of $h \bmod 20$, only 0, 1, 2 and 3 give equal remainders. So a fraction $4/20 = 1/5$ of hosts stay and $4/5$ move. On 100,000 synthetic host names, 0.801 moved.

The general statement is that going from $n$ to $n+1$ nodes moves a fraction $n/(n+1)$ of all hosts, which approaches all of them as the crawl grows. The proof is the same count. Since $n$ and $n+1$ have no common factor, the pair of remainders $(h \bmod n,\ h \bmod (n+1))$ is determined by $h \bmod n(n+1)$, and each pair occurs for exactly one of those $n(n+1)$ values ([[chinese-remainder-theorem|the Chinese remainder theorem]], which proves this correspondence for relatively prime moduli). The pairs with two equal remainders are $(0,0), (1,1), \dots, (n-1, n-1)$, which is $n$ pairs. So $n$ of the $n(n+1)$ values stay, a fraction $1/(n+1)$, and the fraction $n/(n+1)$ moves, provided the hash values are spread evenly over the residues. On the synthetic hosts, going from 10 nodes to 11 moved 0.908, against $10/11 \approx 0.909$.

A move is expensive. The new node has no robots.txt rules or DNS results cached for the host and no record of when the host was last contacted, and the host's URLs in the old node's frontier must all be sent over. An assignment that moved only the fifth that must move would avoid most of that cost, and one exists.

### Consistent hashing

Consistent hashing was introduced by Karger, Lehman, Leighton, Levine, Lewin, and Panigrahy (1997) for distributing web caches. In their words, a consistent hash function is, "roughly speaking", one "which changes minimally as the range of the function changes" (abstract). The idea is to put hosts and nodes on one circle and give each host to the next node along, so that a new node takes hosts only from one neighbor. The usual construction, which the script and the ring figure follow, has three steps:

1. Hash each node's name to a point on a circle, for example a 32-bit value read as a fraction of a full turn.
2. Hash each host name to a point on the same circle.
3. Assign each host to the first node found by moving clockwise from the host's point.

Each node owns the arc that ends at its own point. When a node joins, it takes over only part of one arc: the hosts between its point and the previous node's point. Every other host stays put. When a node leaves, only its own hosts move, to the next node clockwise. UbiCrawler assigned a host to the node with the nearest point instead of the next one clockwise (Boldi et al., 2002, §3), which keeps the same property: a new point takes only hosts that are now nearer to it.

How many hosts the new node takes follows from symmetry. With $n + 1$ nodes placed at independent, uniformly random points, no node is distinguished from the others, so each owns the same expected share of the circle, and the shares sum to 1. Each share is therefore $1/(n+1)$ on average. The hosts that move are exactly the new node's hosts, so the expected fraction that moves is $1/(n+1)$, the least that gives the new node an equal share. For 4 nodes becoming 5 that is one fifth. The script checks the symmetry directly: over 20,000 random placements of 5 points, the mean arc of one of them was 0.1999. A particular placement can give much more or less than the average, as the simulation's table shows.

{{figure: consistent-hashing-ring.svg | Twelve hosts and four nodes, A to D, placed on a circle by hashing their names. Each host belongs to the first node clockwise from it (letters in parentheses). Notice that when node E joins, it takes only the two hosts on the arc immediately before it, cnn.com and unc.edu, from node C, and the other ten hosts keep their nodes. With modular hashing, going from 4 to 5 nodes moved 10 of these 12 hosts.}}

The basic construction does not also divide the work evenly. With one point per node, the arcs in the figure have very unequal lengths: node A's arc is so short that it owns none of the twelve hosts, while D owns five. The remedy is to give each node many points on the circle, often called virtual nodes, so that each node's share is the sum of many short arcs and evens out. Karger et al. (1997, §4.2) already give each cache a number of points proportional to the logarithm of the number of caches, and UbiCrawler replicated each node "a fixed number k of times" (Boldi et al., 2002, §3). A simulation with 100,000 synthetic host names, over 30 random placements of the nodes, gives the fraction of hosts moved when a fifth node joins and the load of the busiest node before it does:

| Points per node | Hosts moved, 4 to 5 nodes | Hosts on the busiest of 4 nodes |
|---|---|---|
| 1 | 0.182 (0.066 to 0.327) | 2.10 (1.88 to 2.84) times an even share |
| 100 | 0.204 (0.187 to 0.212) | 1.08 (1.06 to 1.11) times an even share |
| Modular hashing | 0.801 | 1.005 times an even share |

Each consistent-hashing entry is the median over the 30 placements, with the middle half of the placements in parentheses (rounded to three places, or two for loads); modular hashing has no placement to vary. Loads count hosts, each counted once whatever its size. Both forms of consistent hashing move about the ideal fifth of the hosts. With one point per node, though, the amount moved varies widely with the placement, and the busiest node typically holds about twice its share of hosts. With 100 points per node it holds about 8 percent more hosts than its share. Modular hashing balances the number of hosts almost perfectly and moves four fifths of the hosts. In every run, every host that moved under consistent hashing moved to the new node, as the construction guarantees.

Boldi et al. (2002, Figure 1) report for UbiCrawler that once a substantial number of hosts had been crawled, "the deviation of consistent hashing from perfect balancing is less than 6% when k=100 and less than 4.5% for k=200". The poster does not say how the deviation was measured or with how many nodes, so the figure is not directly comparable with the busiest node's share of hosts in the table.

## Exchanging links between nodes

A node parsing a page finds links to hosts it is not responsible for. Manning, Raghavan, and Schütze (2008, §20.2.1, Figure 20.2) add a **host splitter** to the crawler, after the URL filter. Each link is sent to the node that owns its host, and links received from other nodes enter the local duplicate URL elimination and frontier like any others.

Cho and Garcia-Molina (2002, §3) name the alternatives a crawler has. A node can ignore links into other partitions, which they call firewall mode, and lose the pages reachable only through such links. It can follow them itself once its own partition runs dry (cross-over mode) and fetch some pages twice. Or it can send them to their owners (exchange mode), which avoids both losses at the cost of constant messages. The host splitter is exchange mode.

The exchange stays manageable for three reasons. First, most links stay home. In the WebBase data, crawling processes that divided the pages by a hash of the site name and sent each link at once exchanged 0.4 URLs per page with 2 processes and 0.8 with 16, against 5 URLs per page with 2 processes when pages were divided by a hash of the whole URL (Cho and Garcia-Molina, 2002, §8; the same section's comparison gives 0.5 for site hashing with 2 processes). Second, links can be collected and sent in batches (Croft, Metzler, and Strohman, 2010, §3.2.7). Cho and Garcia-Molina (2002, §3.1) point out that a batch also sends a URL found on several pages only once. Third, a node can keep a set of the most-linked URLs and never send those. Cho and Garcia-Molina (2002, §3.1) propose taking the most popular URLs from a previous crawl, since a few pages receive a large share of all links, and report that keeping the 10,000 to 100,000 most popular URLs at every node cut communication by 40 to 50 percent, with smaller gains beyond 100,000 (§8, summarizing the extended version of their paper).

Bandwidth is not the main cost. At about 40 bytes a URL and 10 kilobytes a page, sending one URL per page uses under 0.4 percent of the download bandwidth, but each message still passes through the network stack of both machines, and Cho and Garcia-Molina (2002, §8) argue that this per-message overhead "can be quite significant" if nodes exchange a message for every page. Batching attacks that cost.

A single site is the extreme case of locality. On 21 December 2026 a crawl of a local copy of this site fetched 900 pages and found 57,309 links in them, counting every anchor, of which 4,426 pointed to other hosts. The site is one host, so a distributed crawler would keep all the rest on the node that found them. Some of the outside links are the same URL on every page, such as the license link in the footer every page shares; a node that keeps a set of popular URLs would never send such a link.

## Testing for copies across nodes

Duplicate URL elimination divides naturally by host, since a URL belongs to one host. The content-seen test does not. Two copies of a page can live on different hosts, and so on different nodes.

The fingerprints of fetched pages are therefore partitioned by the fingerprint itself, not by host. Each node sends the fingerprint of every page it fetches to the node responsible for that fingerprint, which answers whether it has been seen before. The responsible node can be chosen, for example, by taking the fingerprint modulo the number of nodes. Manning, Raghavan, and Schütze (2008, §20.2.1) list three consequences:

1. Most content-seen tests become remote procedure calls, though lookups can be batched.
2. The stream of fingerprints has very little locality, so a cache of popular fingerprints does not help: there are no popular fingerprints.
3. In a continuous crawl a changed page's old fingerprint must be deleted, so the fingerprint is stored in the frontier beside the URL.

The second consequence is the opposite of the link exchange, where links to popular pages repeat and can be filtered. For [[near-duplicate-detection|near-duplicates]], the sketch values (shingles in the source's terms) are partitioned in the same way.

## From the crawl to the index

A distributed crawl leaves its pages spread across many machines, and indexing them is distributed too. [[index-construction|Index Construction]] describes building an inverted index with MapReduce, in which parsers process splits of the collection and inverters gather the postings for ranges of terms. The finished index is then divided among machines for searching, more commonly by document than by term (Manning, Raghavan, and Schütze, 2008, §20.3), as [[search-at-scale|Search at Scale]] explains.

The unit that suits the crawl does not suit the index. Manning, Raghavan, and Schütze (2008, §20.3) note that the documents could be divided the way the crawl divided hosts, all pages of a host on one index node, but that then many queries would draw most of their results from a few hosts, and so a few nodes. Hashing each URL instead spreads the query-time work more evenly. A crawl wants a host's pages together, because politeness and links are per host; a query wants them apart, because on many queries the answers cluster on a few hosts.

## Connectivity servers

A crawl discovers not only pages but the links between them, and the link graph is valuable in itself. [[pagerank|PageRank]], [[hits|HITS]] and other link analysis methods are computed from it, anchor text is gathered along it, and Manning, Raghavan, and Schütze (2008, §20.4) also list crawl control and web graph analysis among its uses. Many applications need two kinds of query answered quickly:

- **out-links**: which pages does page $p$ link to?
- **in-links**: which pages link to page $p$?

A **connectivity server** answers them. The first implementation (Manning, Raghavan, and Schütze, 2008, §20.5) was built at Digital's Systems Research Center for the pages indexed by AltaVista (Bharat, Broder, Henzinger, Kumar, and Venkatasubramanian, 1998). It stored two adjacency lists for every page, its out-links and its in-links, with each page identified by an integer rather than its URL (§2.1). A crawl observes only out-links, since a page lists the pages it links to. The in-link lists are obtained by inverting them: every pair (source, target) is re-sorted by target, the same step that turns documents' term lists into postings lists in [[index-construction|index construction]]. On a 300 MHz Alpha with 4 gigabytes of memory, the prototype answered queries in about 0.1 millisecond per URL returned (§3).

The difficulty is size. Manning, Raghavan, and Schütze (2008, §20.4) take a web of four billion pages with ten links each. Storing both ends of each link as 32-bit page identifiers needs $4 \times 10^9 \times 10 \times 8$ bytes, about 320 gigabytes. A table with one row per page, listing the pages it links to, stores the source implicitly and halves that. The lists should fit in memory for fast access, so they must be compressed further, and the authors write that properties of the web graph bring the requirement "well under 10%" of the 320 gigabytes.

### Compressing the link graph

The web's links are not random, and the compression methods exploit three regularities of the web graph (Manning, Raghavan, and Schütze, 2008, §20.4):

- **Locality.** Many links point to pages on the same host. If pages are numbered in lexicographic order of their URLs, pages on the same host receive nearby numbers. A page's out-links are then often close to its own number.
- **Gaps.** As with postings lists in [[index-compression|Index Compression]], a sorted adjacency list can be stored as the differences between successive identifiers. These are small and encode in few bits.
- **Similarity.** Pages on the same host often have nearly identical link lists, since they share a template of links, such as those to a copyright notice or terms of use. A list can be encoded as a reference to a similar, earlier list plus the differences.

Numbering by URL is what turns the first regularity into the second; [[index-compression|Index Compression]] makes the same move for postings under the name docID reassignment. A small example shows locality and gaps working together. Suppose pages are numbered in URL order and page 1001 links to pages 1000, 1002, 1003, 1010, 1011, 1050 and 2040. Most of them are on its own host and so numbered nearby. Stored as 32-bit identifiers, the list takes $7 \times 4 = 28$ bytes. Stored as the first identifier followed by the gaps between successive ones, it is

$$1000,\ 2,\ 1,\ 7,\ 1,\ 39,\ 990.$$

[[index-compression|Variable byte encoding]] uses 7 bits of each byte for the number, so every value below 128 fits in one byte and values up to 16,383 in two. The gaps 2, 1, 7, 1 and 39 take one byte each, and 1000 and 990 take two. That is 9 bytes in all, about a third of the original. The Link Database goes one step further and stores even the first entry as a difference from the page's own number (Randall et al., 2002, §3.1). Postings lists in current search engines use codes that compress a whole run of gaps at once instead of one gap at a time; [[modern-postings-compression|Modern Postings Compression]] works them bit by bit, and a sorted adjacency list, being a sorted list of integers too, can be encoded the same way.

**Example (links without locality).** If the seven links instead pointed to random pages among the four billion, gap encoding would no longer save space. The gaps would be in the hundreds of millions, needing four or five bytes each. Over 30 random draws, the list took a median of 32 bytes (middle half 32 to 33, range 30 to 34), against 28 at a flat 32 bits. Locality is what makes the gaps small.

The third idea goes further. Suppose page 1004, on the same host, links to the same pages as page 1001 except 1050, and also to 1012. On its own, its list is $1000, 1002, 1003, 1010, 1011, 1012, 2040$, with gaps $1000, 2, 1, 7, 1, 1, 1028$, which again take 9 bytes. Stored by reference it needs four items:

- which earlier row to copy, here the row 3 places back (page 1001);
- how many of that row's entries to drop, here 1;
- which one, here the sixth entry (1050);
- the entries to add, here 1012, written as its distance of 8 from the page's own number 1004.

At one byte each that is 4 bytes in place of 9, and copying the row, dropping its sixth entry and inserting 1012 rebuilds the list exactly. The byte layout is this page's, chosen to make the count concrete; real systems pack these fields into variable-length codes, and the Link Database's records have the same three parts: a reference, the positions to delete, and the entries to add (Randall et al., 2002, §4.4). The scheme Manning, Raghavan, and Schütze (2008, §20.4) describe looks for the prototype only among the seven preceding rows, so that the offset fits in 3 bits, a choice they say was "optimized empirically", and which also spares the encoder a search among many candidates. Problems 3 and 4 below take up the two questions that choice raises.

Reference compression has a price at query time. To rebuild a row, the server must first rebuild the row it refers to, which may refer to another. Manning, Raghavan, and Schütze (2008, §20.4) write that in practice "this does not happen very often", and propose a threshold of similarity for accepting a prototype. Boldi and Vigna (2004, §6) found that when nothing limits them, the reference chains "of actual Web graphs reach more than one hundred depth levels". The Link Database and WebGraph both cap the length of a chain.

### From 32 bits a link to about 3

The connectivity server's history is a sequence of attempts to keep a growing graph in memory. The first version of the Link Database, the Connectivity Server's store of links, held each link as a 32-bit integer in each list; with 8 gigabytes of memory it could hold about 100 million pages, "much of the Web in 1998" (Randall et al., 2002, abstract and §1). As the web grew, its builders chose compression over moving the graph to disk, because algorithms in memory are simpler to write.

Their second version stored each list as gaps in a variable-length code of 4-bit units, relying on locality and on URL-ordered numbering (§3). The third added references to earlier lists, choosing the best of the previous 8 lists as prototype and allowing chains of fewer than 4 hops (§4.4); these were their defaults, chosen because larger values barely shrank the database but slowed access. On the first 7 days of a 58-day crawl made in the summer of 2000, 61 million URLs and 1 billion links, the third version took 5.61 bits per out-link and 5.66 per in-link, against 24 and 34 for the first version in the report's table, which counts index arrays and code tables (Table 2; the report does not say why the first version's out-links come to fewer than 32 bits). Compression was paid for in access time: a random scan of the in-link lists took 336 nanoseconds per link against 72 for the uncompressed version, while, by the authors' estimate for an algorithm that keeps only the in-link lists in memory (assuming 17 out-links per URL), their 16-gigabyte machine could hold about 862 million pages instead of 214 million (§5).

The WebGraph framework (Boldi and Vigna, 2004) took the same ideas further. It credits gap compression after lexicographic ordering to the Connectivity Server and reference compression to the Link Database (§7). Its own additions rest on two observations in its data (§2): similar lists tend to share long runs, so the copied entries can be given as blocks instead of one bit per entry, and many links point to consecutive pages, so they can be stored as intervals. It caps chains with a parameter called the maximum reference count (§4). WebGraph compressed the WebBase graph of January 2001, 118 million pages and 1 billion links, to as little as 3.08 bits per link, and its in-link graph to 2.89 (abstract; the date is from Table 7). Manning, Raghavan, and Schütze (2008, §20.4) report that the series of techniques "appears to use as few as 3 bits per link, on average", against 64 for the plain representation, and in 2008 called Boldi and Vigna's scheme "currently believed to be the best published scheme" (§20.5). At 3 bits, the forty billion links of the four-billion-page example take $4 \times 10^{10} \times 3 / 8$ bytes, or 15 gigabytes, where 320 were needed.

### This site's link graph

This site's link graph shows locality and shared template links, the regularities that link-graph compression exploits, on a small scale. The crawl of 21 December 2026 found 22,563 distinct links among its 900 pages, a mean of 25.1 per page. Four pages were each linked from all 899 others: the home page and the Library from the header, Contact and Privacy from the footer. Those four entries, repeated in every page's list, account for 3,596 of the links, about 16 percent of the graph (the site's arithmetic from the crawl's counts). They are the redundancy that reference compression removes: every page's list contains the same template entries, and only what differs needs to be written.

## Terms used on this page

- **Node**: one machine of a distributed crawler, responsible for a set of hosts.
- **Host splitter**: the module that sends each link to the node that owns its host.
- **Consistent hashing**: an assignment of hosts to nodes on a circle that moves only the hosts the change requires when a node joins or leaves.
- **Virtual nodes**: the many points one node is given on the circle so that its share evens out.
- **Connectivity server**: a store of the link graph that answers in-link and out-link queries from memory.
- **Adjacency list**: the sorted list of page identifiers a page links to (out-links) or is linked from (in-links).
- **Reference compression**: encoding an adjacency list as a reference to an earlier, similar list plus the entries to drop and add.
- **Reference chain**: the sequence of lists that must be decoded, each referring to the next, before a given list can be rebuilt.

## Worked problems

Problems 1, 2, 4 and 5 are adapted from Exercises 20.1, 20.2, 20.4 and 20.5 of Manning, Raghavan, and Schütze (2008), restated and solved in our words. Problems 3 and 6 are posed on this page's examples. The numbers are checked in `host_assignment.py`.

**Problem 1 (adapted from Exercise 20.1).** Why is it better to divide hosts among the nodes of a distributed crawler than to divide individual URLs?

There are three reasons, and each follows from something that is kept per host.

- **Politeness.** The delay between requests to a host must be enforced by whoever sends the requests. If one node sends all of them, it enforces the delay from its own records. If a host's URLs were spread over several nodes, each would have to ask the others when the host was last contacted before every fetch.
- **Fewer links to exchange.** Most links on a page point to the same host. With hosts as the unit, those links belong to the node that found them and are never sent. With URLs as the unit, a link would belong to another node with probability $(n-1)/n$ for $n$ nodes, whatever host it pointed to. Cho and Garcia-Molina's measurement agrees: with 10 out-links a page and 2 nodes, the expected count is $10 \times 1/2 = 5$, and their crawl with 2 processes and URLs assigned by hash exchanged 5 URLs per page (2002, §8).
- **Caches.** The robots.txt rules and the DNS result for a host are fetched once and kept by the node that crawls it. With URLs as the unit every node would fetch and store them for nearly every host.

**Problem 2 (adapted from Exercise 20.2).** Why should the host splitter come before duplicate URL elimination?

Because each node's set of URLs already seen covers only its own hosts. A link to a host owned by another node cannot be tested where it was found: the local set does not hold that host's URLs, so the test would pass every time and prove nothing. The link must first be sent to its owner, and the owner tests it against the one set that can answer. Placing the splitter first also keeps each node's set small, a share of the whole in proportion to its share of hosts, where testing before splitting would require every node to hold the URLs of every host.

**Problem 3 (seven nodes from six).** A crawl of 6 nodes assigns hosts by hash modulo 6 and adds a seventh node. What fraction of hosts moves under modular hashing, and what fraction under consistent hashing?

Under modular hashing a host stays only if $h \bmod 6 = h \bmod 7$. The two remainders are determined by $h \bmod 42$, and they are equal exactly for the six values 0 to 5. So $6/42 = 1/7$ of the hosts stay and $6/7 \approx 0.857$ move. On the 100,000 synthetic host names, 0.858 moved. Under consistent hashing the expected fraction is the new node's share, $1/7 \approx 0.143$. Modular hashing moves six times as many hosts as necessary, and the factor is $n$ in general, since $\frac{n/(n+1)}{1/(n+1)} = n$.

**Problem 4 (adapted from Exercise 20.4).** A scheme that encodes a row by reference to one of the seven preceding rows uses three bits to name the row. Why seven and not eight, when three bits can name eight things?

Because one of the eight values is needed to say that there is no prototype. Some rows resemble none of their predecessors, for example the first row of each new site, and those are written out in full. The decoder must be told which case it is reading. With three bits, seven values name offsets 1 to 7 and the eighth means "no reference, the list follows". Using all eight values for offsets would need a separate flag bit on every row to mark the rows without a prototype. The Link Database makes the same choice: its reference field runs from 0 to the window size, and 0 means the list is written in full (Randall et al., 2002, §4.4).

**Problem 5 (adapted from Exercise 20.5).** Decoding a row may require decoding the row it refers to, and so on. Construct an example in which the number of levels of indirection grows linearly with the number of rows.

Let row 1 be the list $\{1\}$, written in full, and for each $i \ge 2$ let row $i$ be the list $\{1, 2, \dots, i\}$, encoded as "the same as the row at offset 1, with $i$ added". Each row differs from the one before by a single entry, so the encoder is right to choose it as prototype every time. To decode row $n$ the server must first decode row $n - 1$, which needs row $n - 2$, and so on down to row 1: $n - 1$ levels of indirection for row $n$, which the script confirms by decoding rows 1, 2, 5 and 8. The cost of answering a query grows with the position of the row.

Manning, Raghavan, and Schütze (2008, §20.4) propose a threshold of similarity: a row is coded by reference only if the prototype is similar enough, and too low a threshold makes reconstruction pass through many levels. A threshold alone does not stop this example. Row $i$ shares $i - 1$ of its $i$ entries with the row before it, a Jaccard coefficient of $(i-1)/i$, which approaches 1, so any threshold below 1 accepts every prototype from some row on. Bounding the depth requires an explicit limit on the length of reference chains: the encoder writes a row in full whenever coding it by reference would exceed the limit. WebGraph's maximum reference count (Boldi and Vigna, 2004, §4) and the Link Database's limit on hops (Randall et al., 2002, §4.2) are such limits. With a limit of $L$, decoding any row follows at most $L$ references, at the cost of one full row in every $L + 1$ in this example.

**Problem 6 (gap-encoding a list).** Page 5000 links to pages 4998, 5001, 5002, 5003, 5040, 5300, 9000 and 70000. How many bytes does the list take as 32-bit identifiers, and how many as variable-byte gaps?

As 32-bit identifiers the eight entries take $8 \times 4 = 32$ bytes. The gaps are the first identifier and then the differences:

$$4998,\ 3,\ 1,\ 1,\ 37,\ 260,\ 3700,\ 61000.$$

A variable-byte code holds 7 bits of the number in each byte, so one byte covers values up to 127, two bytes up to 16,383, and three bytes up to 2,097,151. The values 3, 1, 1 and 37 take one byte each. The values 4998, 260 and 3700 take two. The value 61000 takes three. The total is $4 \times 1 + 3 \times 2 + 3 = 13$ bytes, about 41 percent of the original. The five links to the page's own neighborhood cost 6 bytes in all, and the three distant ones cost 7.

## Locality decides what a large crawl can do cheaply

Whatever stays within one host stays cheap at web scale: on one node during the crawl, and in a narrow range of numbers in the link graph. Hashing by host keeps a host's politeness delays, caches and most of its links on one node, about 9 links in 10 in the WebBase data, and consistent hashing keeps that assignment in place when nodes join or fail, moving an expected $1/(n+1)$ of the hosts where modular hashing moves $n/(n+1)$. Numbering pages by URL turns the same locality into small gaps and similar neighboring lists: one page's 28 bytes of links became 9, and a similar page's list took 4 by reference. What crosses hosts costs more. Copied content needs a remote lookup with no cache to help, links to other hosts need messages, and links to random pages took a median of 32 bytes where 28 would have done without any coding. Locality is not always wanted: an index divided by host would, on many queries, draw most results from a few hosts and so load a few machines, which is why Manning, Raghavan, and Schütze suggest hashing each URL to its index node instead.

The stored graph says which pages link where. [[pagerank|PageRank]] computes from it a single score of which pages matter most, and [[hits|HITS: Hubs and Authorities]] scores the pages of a small graph built for one query, the kind of neighborhood Bharat et al. (1998, §4.2) used a connectivity server to build. [[near-duplicate-detection|Near-Duplicate Detection]] gives the sketches whose values the content test partitions across nodes, and [[search-at-scale|Search at Scale]] divides the index that the crawl feeds.

## References

- Bharat, K., Broder, A., Henzinger, M., Kumar, P., and Venkatasubramanian, S. (1998). The connectivity server: Fast access to linkage information on the web. *Computer Networks and ISDN Systems*, 30(1–7), 469–477. Consulted in the WWW7 proceedings' HTML version; sections follow it.
- Boldi, P., Codenotti, B., Santini, M., and Vigna, S. (2002). UbiCrawler: Scalability and fault-tolerance issues. Poster, *Proceedings of the Eleventh International World Wide Web Conference (WWW 2002)*, Honolulu.
- Boldi, P., Codenotti, B., Santini, M., and Vigna, S. (2004). UbiCrawler: A scalable fully distributed web crawler. *Software: Practice and Experience*, 34(8), 711–726. Abstract only.
- Boldi, P., and Vigna, S. (2004). The WebGraph framework I: Compression techniques. In *Proceedings of WWW 2004*, 595–602.
- Cho, J., and Garcia-Molina, H. (2002). Parallel crawlers. In *Proceedings of the Eleventh International World Wide Web Conference (WWW 2002)*, 124–135.
- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, section 3.2.7. Addison-Wesley.
- Karger, D., Lehman, E., Leighton, T., Levine, M., Lewin, D., and Panigrahy, R. (1997). Consistent hashing and random trees: Distributed caching protocols for relieving hot spots on the World Wide Web. In *Proceedings of the 29th ACM Symposium on Theory of Computing (STOC 1997)*, 654–663.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 20.2, 20.3, 20.4 and 20.5. Cambridge University Press. Consulted in the online edition (2009), whose section and exercise numbers match the print edition.
- Randall, K. H., Stata, R., Wickremesinghe, R. G., and Wiener, J. L. (2002). The Link Database: Fast access to graphs of the web. In *Proceedings of the Data Compression Conference (DCC 2002)*, 122–131. Consulted as SRC Research Report 175, Compaq Systems Research Center, 16 November 2001; sections, tables and numbers follow the report.
