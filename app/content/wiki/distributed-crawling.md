---
title: Distributed Crawling and Connectivity Servers
summary: Crawling the web with many machines. Dividing hosts among crawler nodes, exchanging URLs, keeping duplicate detection consistent, and handing the crawl to distributed indexing, followed by connectivity servers, which store the web's link graph compactly enough to answer link queries quickly.
tags: information retrieval, web crawling, distributed systems, link analysis
topic: web-crawling
---

A single machine running the [[crawler-architecture|crawler architecture]] described earlier can fetch a few hundred pages a second. At that rate, fetching ten billion pages once would take about a year, and a search engine must also revisit pages to keep them [[crawl-freshness|fresh]]. Web-scale crawling is therefore distributed across many machines, often in several data centers. This article describes how the work is divided, and then the connectivity server, which stores the link structure the crawl discovers.

## Dividing the work

The natural unit of division is the **host**. Each crawler node is made responsible for a set of hosts, and it fetches every URL on those hosts and no others. Assigning by host, rather than by individual URL, has two advantages. [[crawler-politeness|Politeness]] stays local, since all requests to a host come from one node, which can enforce the delay between them without consulting the others. Caches stay effective, since the node that crawls a host also holds its robots.txt rules and DNS results.

A simple assignment hashes the host name and takes the result modulo the number of nodes. Simple modular hashing reassigns almost every host when a node is added or fails. UbiCrawler (Boldi, Codenotti, Santini, and Vigna, 2004) used **consistent hashing** instead, which moves only the hosts of a node that leaves, or the hosts taken over by a node that joins. Geographic distribution can refine the assignment, giving each data center the hosts that are close to it on the network.

## Exchanging URLs

A node parsing a page finds links to hosts it is not responsible for. Manning, Raghavan, and Schütze (2008, §20.2.1) add a **host splitter** to the crawler, after the URL filter: each link is sent to the node that owns its host, and links received from other nodes enter the local duplicate URL elimination and frontier like any others.

The exchange would be expensive if every link were sent separately, but two properties keep it manageable. Most links point to pages on the same host, so most links found by a node are its own. In the [[crawler-architecture|crawl of this site]], only 34 of 1,640 links pointed elsewhere, though a single site is an extreme case. The links that must be sent can also be batched, and links to very popular pages, which appear on many hosts, can be filtered locally with a cache of URLs known to be already seen, so they are not sent repeatedly.

## Duplicate content across nodes

Duplicate URL elimination partitions naturally by host, since a URL belongs to one host. The "content seen?" test does not. Two copies of a page can live on different hosts, and so on different nodes. The fingerprints of fetched pages are therefore partitioned by the fingerprint itself, not by host: each node sends the fingerprint of every page it fetches to the node responsible for that fingerprint, chosen for example by taking the fingerprint modulo the number of nodes, which answers whether it has been seen before (Manning, Raghavan, and Schütze, 2008, §20.2.1). Most of these tests are therefore remote calls, though lookups can be batched. For [[near-duplicate-detection|near-duplicates]], the sketch values can be partitioned the same way.

## From crawl to index

A distributed crawl produces its pages spread across many machines, and indexing them is distributed too. [[index-construction|Index construction]] describes building an inverted index with MapReduce, in which parsers process splits of the collection and inverters gather the postings for ranges of terms. The finished index is then partitioned for searching, almost always by document, as [[search-at-scale|search at scale]] explains.

## Connectivity servers

A crawl discovers not only pages but the links between them, and the link graph is valuable in itself. [[pagerank|PageRank]] and other link analysis methods are computed from it, anchor text is gathered along it, and link patterns help detect spam. Many applications need two kinds of query answered quickly:

- **out-links**: which pages does page $p$ link to?
- **in-links**: which pages link to page $p$?

A **connectivity server** answers them (Bharat, Broder, Henzinger, Kumar, and Venkatasubramanian, 1998). It stores two adjacency lists for every page, its out-links and its in-links, with each page identified by an integer rather than its URL. The difficulty is size. A web of four billion pages with an average of ten links each, storing both ends of each link as 32-bit page identifiers, needs $4 \times 10^9 \times 10 \times 8$ bytes, about 320 gigabytes (Manning, Raghavan, and Schütze, 2008, §20.4). The lists should fit in memory for fast access, so they must be compressed.

### Compressing the link graph

The compression methods exploit regularities of the web graph (Manning, Raghavan, and Schütze, 2008, §20.4):

- **Locality.** Most links point to pages on the same host. If pages are numbered in lexicographic order of their URLs, pages on the same host receive nearby numbers, and a page's out-links are mostly close to its own number.
- **Gaps.** As with postings lists in [[index-compression|index compression]], a sorted adjacency list can be stored as the differences between successive identifiers, which are small and encode in few bits.
- **Similarity.** Pages on the same host often have nearly identical link lists, since they share navigation menus. A list can be encoded as a reference to a similar, earlier list plus the differences.

The Link Database (Randall, Stata, Wickremesinghe, and Wiener, 2002) and the WebGraph framework (Boldi and Vigna, 2004) combined these ideas and reduced large crawled web graphs to a few bits per link, small enough to hold billions of links in the memory of one machine.

This site's link graph showed the same regularities on a small scale. When the site had 82 pages, of the 1,115 distinct links among them, 162 point to just two pages, the home page and the Academics page, which are linked from every page's navigation menu, and another 78 pointed to the CSC 790 course page. Every wiki article's out-link list contained the same few entries, exactly the redundancy that reference compression removes.

## References

- Bharat, K., Broder, A., Henzinger, M., Kumar, P., and Venkatasubramanian, S. (1998). The connectivity server: Fast access to linkage information on the web. In *Proceedings of the Seventh International World Wide Web Conference (WWW7)*, 469–477.
- Boldi, P., Codenotti, B., Santini, M., and Vigna, S. (2004). UbiCrawler: A scalable fully distributed web crawler. *Software: Practice and Experience*, 34(8), 711–726.
- Boldi, P., and Vigna, S. (2004). The WebGraph framework I: Compression techniques. In *Proceedings of WWW 2004*, 595–602.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 20.2.1 and 20.4. Cambridge University Press.
- Randall, K. H., Stata, R., Wickremesinghe, R. G., and Wiener, J. L. (2002). The Link Database: Fast access to graphs of the web. In *Proceedings of the Data Compression Conference (DCC 2002)*, 122–131.
