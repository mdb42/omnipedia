---
title: Search at Scale
summary: How a search engine answers queries over an index too large for one machine. An illustrative billion-document index sized by hand (10 shards from its size, 41 replicas from its load, 410 machines), then partitioning by document or by term, what shard-local statistics cost on Reuters-21578, replication and the in-memory index, caching, tiers, safe and unsafe pruning, staged ranking, and the tail latency that fan-out creates, with hedged requests and good-enough answers as remedies. Then freshness, from batch rebuilds and MapReduce to auxiliary indexes and incremental indexing, the same design in Elasticsearch and Solr, and five worked problems.
tags: information retrieval, web search, distributed systems, efficiency
parent: information-retrieval-foundations
---

An index too large for one machine is split by document into shards, each copied onto replicas; a query goes to one copy of every shard. For an illustrative billion documents, a positional index of up to 580 GB needs 10 shards of 64 GB, and 10,000 queries per second need 40 replicas plus a spare: 410 machines. Size sets shards; load sets replicas. A two-term query moves over a thousand times fewer bytes under document partitioning than under term partitioning, but shard-local idf errs on rare terms (median 0.60 for terms in under ten Reuters stories, 8 shards). With 100 shards each slow 1 percent of the time, independently, 63 percent of queries wait for a straggler. Limits: hardware figures are illustrative; real delays are partly correlated.

Suppose a search engine must hold a billion documents and answer ten thousand queries a second at its busiest. Croft, Metzler, and Strohman (2010, §5.6.3, pp. 158–159) put what one typical computer can handle, optimistically, at a few hundred million pages, and not at the response times users expect. The work per query is large too. In 2003, engineers at Google reported that a query read hundreds of megabytes of data and used tens of billions of CPU cycles on average (Barroso, Dean, and Hölzle, 2003, p. 22). Their peak load was thousands of queries per second. At one or two billion cycles a second, tens of billions of cycles is several seconds or more of one processor's time (our arithmetic). The engine answered in a fraction of a second. So the index and the work were spread over many machines, and every machine did only a sliver of each query.

**Search at scale** is the engineering that lets one logical search engine run on many machines. Each query is split across the machines, and each machine handles only its share. The ranked list a person sees must still look as if one machine had scored the whole collection, although no machine holds the whole collection. A score that depends on how rare a word is needs counts over the whole collection, and a list merged from many machines arrives only when the slowest machine answers. The same decisions recur at every size. Google's index grew from about 70 million documents in 1999 to many billions in 2009 (Dean, 2009, slide "1999 vs. 2009"). A company running a search cluster of a handful of nodes chooses how many shards and replicas to keep.

This page assumes [[search-engine-architecture|The Architecture of a Search Engine]], whose inverted index and query process are the pieces being distributed. It also assumes [[how-web-search-answers-a-query|How a Web Search Engine Answers a Query]], which follows one query to the index servers and gives it a latency budget. It is the home of the sizing of shards and replicas, the comparison of document and term partitioning, the error of shard-local statistics, and fan-out tail latency. It follows Manning, Raghavan, and Schütze (2008, §§4.4–4.5 and 20.3), Croft, Metzler, and Strohman (2010, §§5.6.3–5.6.4 and 5.7.3–5.7.6), Barroso, Dean, and Hölzle (2003) and Dean and Barroso (2013).

## Why one machine is not enough

Three quantities grow with a search service, and each strains a single machine in a different way. The collection grows, until its index no longer fits in one machine's memory and postings must be read from disk. The query rate grows, until one machine cannot keep up. And the work per query grows as ranking models become more expensive, even when the collection does not. Dean (2009, slide "Retrieval System Dimensions") lists these among the quantities a retrieval system must trade against one another, with index freshness and query latency. He puts the engineering difficulty at roughly their product.

Each pressure has its own remedy. **Partitioning** divides the index so that each machine holds a manageable piece. **Replication** copies each piece, so that many queries are served at once and one failed machine does not take the service down. **Caching**, **tiering** and **staged ranking** reduce the work per query. The remedies interact: replicas made for capacity also survive failures, and a cache becomes part of the capacity it saves.

The first remedy needs a number to start from: how large is the index for a billion documents? A rough calculation puts it at several hundred gigabytes.

### An index on the back of an envelope

The size of a large index can be estimated from figures measured on a small collection. The Reuters RCV1 collection, used throughout Manning, Raghavan, and Schütze (2008), has 800,000 documents and about 100 million postings (§5.3 and Table 4.2). A posting here is one docID in one postings list. Each document therefore contributes about 125 postings, one for each distinct term it contains. Stored as 32-bit integers, those docIDs take 400 megabytes. The [[index-compression|compressed]] gaps between docIDs take about 116 megabytes with variable byte codes and 101 megabytes with gamma codes (Table 5.6). That is 32, 9.28 and 8.08 bits per posting.

Those rates carry over to a larger collection of similar documents. Suppose the collection grows $n$-fold with the same mix of documents. Each term's document frequency grows about $n$-fold too, so the average gap between postings, $N/\text{df}$, stays the same. Here $N$ is the number of documents and $\text{df}$ the number that contain the term. A gap code then spends about the same number of bits per posting. The argument is approximate in one respect. A larger collection also contains terms the smaller one never used, because the vocabulary keeps growing with the collection, which is Heaps' law in [[term-statistics|term statistics]]. Those new terms are rare, so their gaps are long and their postings cost more bits each. They are also a small share of all postings, and the estimate below ignores them. For a hypothetical collection of one billion documents (values from `tools/experiments/foundations/scale_arithmetic.py`, rounded to the nearest gigabyte):

| Quantity | Value |
|---|---|
| Postings, $10^9 \times 125$ | $1.25 \times 10^{11}$ |
| DocIDs as 32-bit integers | 500 GB |
| Variable byte codes on gaps | 145 GB |
| Gamma codes on gaps | 126 GB |
| With term frequencies and positions, 2 to 4 times the variable-byte figure | 290 to 580 GB |

The last row uses the rule of thumb that a positional index is two to four times as large as a non-positional one (Manning, Raghavan, and Schütze, 2008, §2.4.2). A positional index of 580 GB does not fit in the memory of one machine. Suppose each machine devotes 64 GB of memory to the index, an illustrative figure. Then the index needs $\lceil 580 / 64 \rceil = 10$ shards.

Query load sets a second number. Suppose one copy of all ten shards can answer 250 queries per second, and the service must handle 10,000 queries per second at its peak. Then it needs $10{,}000 / 250 = 40$ replicas of the shard set, 41 with one spare, and $10 \times 41 = 410$ machines.

The number of shards came from the size of the index and the number of replicas from the query load, and the two multiply. Barroso, Dean, and Hölzle (2003, p. 24) state the same division for Google's index servers: adding machines to each shard's pool increases serving capacity, and adding shards accommodates index growth. Real engines are larger by orders of magnitude, because web documents are longer than news stories and web collections are far larger than a billion pages. The arithmetic has the same form.

**Example (traffic doubles, the collection does not).** If peak traffic doubles and the collection stays the same size, the number of replicas changes and the number of shards does not. The shard count depends only on how much index must fit in memory, so it stays at 10, while twice the traffic needs about twice as many copies. Doubling the collection at constant traffic does the opposite.

Memory is not the only reason to add shards. A shard with fewer documents scores its share of a query faster, so more shards also mean a faster answer. Barroso, Dean, and Hölzle (2003, p. 24) report that because shards need not communicate with one another, the speedup from adding them is nearly linear. Dean (2009, slide "Implications of Ever-Wider Sharding") gives the other side. Shards must be added to keep response time low as the index grows, but the total cost of a query rises with the number of shards. Each shard needs at least one disk seek per query term, even for a very rare term. A further cost of many shards, the wait for the slowest, is the subject of the section on tail latency.

## Partitioning the index

Ten shards is a count, and it leaves open how the index is cut. There are two natural ways to divide an inverted index among machines (Manning, Raghavan, and Schütze, 2008, §20.3, p. 454).

**Document partitioning**, also called local index organization, assigns each machine a subset of the documents and builds a complete, independent index over that subset. Each machine, often called a **shard**, holds the postings for every term, but only for its own documents. A query is sent to every shard, and each shard ranks its own documents and returns its best $k$. A coordinating machine, called a **broker** or aggregator, merges the lists into a single ranking.

**Term partitioning**, also called global index organization, assigns each machine a subset of the vocabulary and stores the complete postings lists for those terms. A query is sent only to the machines that hold its terms, and their lists are combined to produce the result.

{{figure: partitioning.svg | The same term-document matrix of six terms and eight documents divided two ways. Notice where the work lands for the query arctic climate. Divided by document into four shards, every machine reads a short piece of both postings lists. Divided by term among three machines, only machine M1 is involved, but it must read both lists in full.}}

The table compares the two designs on the costs that decide between them:

| | Document partitioning | Term partitioning |
|---|---|---|
| Machines involved per query | All shards | Only those holding the query's terms |
| Work per machine per query | Small: a short postings list for every query term | Large for common terms: entire postings lists |
| Data moved between machines | Only each shard's top $k$ results | Whole postings lists, or partial results passed along |
| Load balance | Even, if documents are spread randomly | Uneven: machines holding popular terms become hot spots |
| Collection statistics | Each shard sees only local document frequencies | Each term's statistics are complete on one machine |
| Adding documents | Add to one shard or add a shard | Touches the postings of many terms on many machines |

Term partitioning has a real attraction. A two-word query involves only two machines, so in principle a stream of queries with different terms keeps different machines busy at once (Manning, Raghavan, and Schütze, 2008, §20.3). It also needs fewer disk seeks: a query of $k$ terms on $n$ servers costs on the order of $kn$ seeks under document partitioning and $k$ under term partitioning (Croft, Metzler, and Strohman, 2010, §5.7.5, p. 181). The attraction fails on the bytes that must cross the network.

**Example (bytes moved by a two-term query).** In the billion-document collection above, take a query whose two terms occur in 1 percent and 0.1 percent of documents. Under term partitioning it involves two machines; under document partitioning into 10 shards it involves ten. Term partitioning nevertheless moves more bytes between machines, by a factor of more than a thousand.

The two postings lists hold 10 million and 1 million docIDs. Their sizes follow from how a variable byte code works: it spends whole bytes, one for a gap below 128 and two for a gap below 16,384. The first term's gaps average 100 and the second's average 1,000. Suppose the documents containing a term are scattered at random, so that each document contains it with probability $q$ independently. A gap is at least $g$ when the $g - 1$ documents after a posting all lack the term, which has probability $(1 - q)^{g - 1}$. A second byte is needed when the gap is at least 128:

$$(1 - 0.01)^{127} \approx 0.28, \qquad (1 - 0.001)^{127} \approx 0.88.$$

Gaps of 16,384 or more are too rare to matter for either term. The lists therefore take about $10^7 \times 1.28$ bytes, or 12.8 MB, and $10^6 \times 1.88$ bytes, or 1.9 MB. The collection-wide average of 9.28 bits per posting does not apply to a single list. It would give 11.6 MB and 1.2 MB, but it is an average over all terms, and most postings belong to frequent terms with short gaps. Both terms here have longer gaps than that average reflects, the second by far.

Under term partitioning, the shorter list must travel to the machine holding the longer one, or both to a third, and both lists are read in full. Under document partitioning, each shard reads only its tenth of each list. It then returns its top 10 results at 12 bytes each, for a docID and a score. The total is $10 \times 10 \times 12 = 1{,}200$ bytes. The shorter list alone is about 1,570 times that.

The postings list of a common term is enormous, and under term partitioning it must be shipped and combined, so the machines that hold popular terms become bottlenecks. Manning, Raghavan, and Schütze (2008, §20.3) add two further difficulties. Balancing the load depends on which terms queries use together, which drifts over time and can change in sudden bursts. And term partitioning makes dynamic indexing, adding documents to a live index, more difficult. Croft, Metzler, and Strohman (2010, §5.7.5) add a third: each query is processed by one processor instead of many, which raises its latency.

Earlier comparisons, from 1993 to 2002, pointed both ways. Moffat, Webber, Zobel, and Baeza-Yates (2007, p. 207) summarize them, some finding term partitioning superior and others document partitioning. They proposed a pipelined design, in which a partly evaluated query is passed among the machines that hold its terms. They measured it against both designs on a large collection with a realistic query log. Pipelining was more efficient and scaled better than plain term partitioning, but uneven load between machines kept it from matching document partitioning in peak query throughput (p. 207). Their conclusion is conditional: "Until these problems are resolved, document partitioning remains the preferred method" (p. 206). They also suggest that pipelining "may well be the method of choice" where query terms are less skewed, for example if answers to frequent queries are cached (p. 207). Croft, Metzler, and Strohman (2010, §5.7.5) summarize the later view: term distribution is rarely worth the effort. Google's serving system partitioned by document (Barroso, Dean, and Hölzle, 2003, p. 23). Dean (2009, slide "Ways of Index Partitioning") judged that in Google's computing environment, partitioning by document made more sense.

How documents are assigned to shards matters as well. One simple choice puts all pages from a host on one shard. Manning, Raghavan, and Schütze (2008, §20.3, pp. 454–455) warn that many queries would then draw most of their results from a few hosts and therefore from a few shards. Hashing each URL spreads the query-time work more evenly. Barroso, Dean, and Hölzle (2003, p. 23) describe each of Google's shards as a randomly chosen subset of the documents.

Document partitioning also isolates failures, and random assignment makes the loss even. If one shard does not respond, the query can still be answered from the others. Each shard holds a random tenth of the collection, so on average the lost recall is about that tenth. For a particular query it can be large, for example when the one page a navigational query seeks is on the missing shard.

### What local statistics cost

Document partitioning has one subtle cost. Ranking functions such as [[tf-idf|TF-IDF]] and [[okapi-bm25|BM25]] depend on collection-wide statistics, such as document frequency and average document length. A shard that computes them over its own documents scores slightly differently from its neighbors, so the merged ranking compares scores that are not quite comparable. Croft, Metzler, and Strohman (2010, §5.7.5, pp. 180–181) put the risk plainly. In very large clusters the statistics on different index servers "can vary wildly", and the same document could receive very different scores depending on which server holds it.

Random assignment explains which terms suffer. A shard is then a random sample of the collection, and a sample estimates a common term's frequency well and a rare term's badly. For a term in thousands of documents, each shard holds close to its fair share, and its local idf is close to the global one. A term in a few dozen documents can have very different document frequencies on different shards. Rare terms are most of the vocabulary, and they are also the terms whose idf is largest.

**Example (a word in a thousand stories and a word in two).** On a typical shard, the idf of a word in only two stories is far more wrong than that of a word in a thousand. With eight shards, those two stories usually land on different shards (with probability $7/8$), and each of the two shards sees a document frequency of 1 among an eighth of the collection. The measurement below confirms it.

The size of the effect can be measured. We split the 10,788 stories of Reuters-21578 at random into shards. For every term on every shard where it occurs, we compare the shard's $\log_{10}(N_s/\text{df}_s)$ with the global $\log_{10}(N/\text{df})$. Here $N_s$ is the number of stories on shard $s$, and $\text{df}_s$ the number of them that contain the term. The table gives the median absolute differences, rounded to two places. They were computed by `tools/experiments/foundations/shard_statistics.py` as the median over 30 random splits, whose interquartile ranges are 0.003 or narrower:

| Global df of the term | Terms | Median idf error, 8 shards | Median idf error, 64 shards |
|---|---|---|---|
| 1 to 9 | 23,559 | 0.60 | 1.33 |
| 10 to 99 | 4,476 | 0.14 | 0.37 |
| 100 to 999 | 1,055 | 0.05 | 0.14 |
| 1,000 or more | 97 | 0.01 | 0.04 |

For scale, idf on this collection runs from 4.03 for a word in a single story down to below 1 for words in more than a tenth of the stories. With eight shards, a term in a few hundred stories, with an idf near 1.5, strays by about 0.05 on a typical shard, a few percent.

The rarest band can be worked out by hand. A term in one story sits on one shard. Its local idf is about $\log_{10}(10{,}788/8)$ instead of $\log_{10}(10{,}788)$, smaller by $\log_{10} 8 \approx 0.90$. A term in two stories that land on different shards is off by $\log_{10} 4 \approx 0.60$, which is the median for the rarest band.

The error grows with the number of shards, because each shard is a smaller sample of the collection. The usual remedy moves the counting out of the query's path. Distributed background processes compute the global statistics and periodically refresh every shard with them (Manning, Raghavan, and Schütze, 2008, §20.3). Each shard then scores with numbers computed before the query, as if it held the whole collection. [[federated-search|Federated search]] proves that with shared statistics the merged ranking is exactly that of a single index, and treats engines that share nothing.

## Replication

Partitioning made the index fit, but one copy of the ten shards answers only its 250 queries a second. **Replication** supplies the rest. Each shard is copied onto several machines, and a load balancer sends each query to one replica of each shard. Doubling the number of replicas roughly doubles the number of queries the system can serve. In Google's 2003 design, each shard was served by a pool of machines, and each query went to one machine in each pool (Barroso, Dean, and Hölzle, 2003, p. 23).

Replicas also provide fault tolerance, and they provide it almost for free. More machines mean more failures. Croft, Metzler, and Strohman (2010, §5.6.3, p. 159) note that inexpensive servers break more often than mainframes, and that the chance of at least one failure rises with every server added. When a replica fails, the load balancer stops sending it queries. Capacity falls by that machine's share, while every part of the index stays available (Barroso, Dean, and Hölzle, 2003, p. 23). Because the replicas already exist for capacity, Barroso, Dean, and Hölzle (p. 24) observe that this fault tolerance "almost comes for free". A large deployment can therefore be pictured as a grid, with shards in one dimension and replicas in the other. As the envelope calculation showed, the size of the index sets the number of shards. The query load, and the failures the service must survive, set the number of replicas.

Replicas changed one more design parameter. Each replica adds memory. Dean (2009, slides "Implications of Ever-Wider Sharding" and "Early 2001: In-Memory Index") describes Google reaching the point where its machines together had enough memory to hold an entire copy of the index. In early 2001 Google began serving its index from memory, which removed disk seeks from the query path. Dean (slide "In-Memory Indexing Systems") reports a large gain in throughput and a large fall in latency, especially at the tail, where expensive queries had needed gigabytes of disk reads. He also lists new problems (slide "In-Memory Indexing Systems"). A query now touched thousands of machines rather than dozens, so the variance of any one machine mattered more. Under availability he lists two problems: each document's index data now had only one or a few replicas, and a "query of death" could kill all the backends at once. Dean and Barroso (2013, p. 79) give the mechanism for the second: a request that exercises an untested code path can crash thousands of servers at once, because the same request reaches every one of them. Both problems return in the section on tail latency.

Vector indexes face the same choice between memory and disk. [[vector-search-on-disk-and-with-filters|Vector search on disk and with filters]] describes DiskANN, which keeps its graph and full vectors on a solid-state drive and only compressed vectors in memory. It is designed so that a query needs only a few dozen reads.

Replication buys capacity with more machines. Caching and the techniques after it buy capacity by skipping work: first by remembering answers, then by not scoring documents that cannot be shown.

## Caching

Query traffic is very uneven. Croft, Metzler, and Strohman (2010, §5.7.6, p. 181) describe query popularity as Zipfian, like word frequencies. A few queries are very popular, and about half of the queries an engine receives each day are unique. The popular head can be answered from memory. Baeza-Yates and colleagues (2007) analyzed caching at two levels:

- **Result caches** store the final results page for a query. When the same query arrives again, the engine returns the stored page without consulting the index at all. A hit saves the most work, but only a repeated query can hit. The cache key must include everything else that changes the results, such as language, location, personalization and, in enterprise search, the user's access rights.
- **Postings caches** store the postings lists of frequently used terms in memory. A new query made of common terms is then answered without reading those lists from disk. A hit saves less than a result-cache hit, but hits are more frequent, because distinct queries share common terms. Croft, Metzler, and Strohman (2010, §5.7.6, p. 182) explain on these grounds why caching postings lists can reach higher hit rates than caching answers.

**Example (a cached page for another country).** The query `jaguar` arrives from a user in Brazil, and a results page for `jaguar` is already in the result cache, computed for a user in the United States. The engine cannot reuse it in general. The cache key includes location because location can change the results. The postings list for `jaguar`, by contrast, is the same for everyone, so a postings-cache hit is safe.

The gain in practice is large. Dean (2009, slide "Caching") reports hit rates of typically 30 to 60 percent in Google's cache servers. The rate depends on how often the index is updated, the mix of query traffic and the level of personalization. The hits tend to be expensive queries as well as popular ones, those with common words and many documents to score. A cache is therefore part of the capacity plan, and that has a cost. Croft, Metzler, and Strohman (2010, §5.7.6, p. 182) warn that a system built for a peak throughput with caching on handles much less with caching off. Dean names the moment it happens: a big latency spike and capacity drop when the index is updated or the cache is flushed. Croft and colleagues advise flushing at off-peak times. A replica count sized with the cache in mind is sized for a warm cache.

Two refinements matter in practice. First, a cache can be divided into a **static** part and a **dynamic** part (Fagni, Perego, Silvestri, and Orlando, 2006). The static part is filled from historical logs with the queries that are always popular. The dynamic part is managed by a replacement policy that tracks what is popular now. Second, because the index changes, a cached result goes stale. Each entry needs an expiry policy, which sets the balance between saving work and showing results that no longer reflect the index. Croft, Metzler, and Strohman (2010, §5.7.6) suggest tying each cache to an index partition, so that the cache is deleted with its partition. [[caching-in-search-engines|Caching in search engines]] derives the hit rate of a cache when query popularity follows a Zipf law, and the hits that an expiry time costs.

Caching interacts with partitioning, too. Moffat and colleagues (2007, p. 228) suggest that caching the answers to frequent queries would ease the load imbalance of term partitioning, since frequent queries tend to contain frequent words. A cache, in effect, moves part of the query process before the query: a question answered once is answered for everyone who asks it again with the same cache key.

## Doing less work per query

A query the cache cannot answer must be scored, and scoring every matching document wastes most of the effort, since a results page shows ten. Croft, Metzler, and Strohman (2010, §5.7.3, p. 170) divide the remedies into reading less of the index and scoring fewer documents. Three techniques do one or both.

**Tiered indexes.** The index is divided by expected quality. The first tier holds the documents more likely to score highly on most queries and is consulted first. Lower tiers are consulted only when the first returns too few results (Manning, Raghavan, and Schütze, 2008, §20.3, p. 455, and §7.2.1; the example of §7.2.1 divides the postings by term frequency instead). When most queries are answered from the first tier, most of the index sits idle for most queries. The saving is approximate. A lower-tier page that would have ranked highly is never considered when the first tier suffices.

**Safe skipping and early termination.** Most documents in the postings lists can never reach the top $k$, and a bound can prove it. Suppose the indexer stores, for each term, the largest contribution it makes to any document's score. Once $k$ documents have been scored, the $k$-th best score is a threshold. A document whose terms' largest contributions add up to less than that threshold cannot enter the results, so it can be skipped unscored. Croft, Metzler, and Strohman (2010, §5.7.3, pp. 175–176) work this through as MaxScore on the query *eucalyptus tree*, where almost all postings of the common word *tree* can be skipped. WAND (Broder, Carmel, Herscovici, Soffer, and Zien, 2003) applies the same kind of bounds to every candidate document.

A common misreading is that skipping documents must cost accuracy. It need not. When the bounds are valid for the full scoring function, a skipped document provably could not have entered the top $k$. The technique then produces exactly the same top $k$ as scoring everything, at a fraction of the cost. Croft and colleagues call such an optimization safe (§2.3.5, p. 26). Early termination, in their account, takes a risk instead. It stops reading before the bounds guarantee anything, for example after a fixed number of postings, or after the highest-quality documents of a list ordered by quality (pp. 176–177). With an upper bound on the scores still to come, even that stop can be made safe (p. 178). Broder and colleagues also made the pruning threshold adjustable. Raising it above the current $k$-th best score skips more documents and saves more work, at the risk of losing some true top-$k$ results. Early termination without a bound and a raised threshold are the settings that trade accuracy for speed; safe skipping does not. Tonellotto, Macdonald, and Ounis (2018) survey these methods. [[dynamic-pruning-with-maxscore-and-wand|Dynamic pruning with MaxScore and WAND]] proves the exactness, and [[block-max-indexes|block-max indexes]] keep it with a bound for every block of a postings list.

**Multi-stage ranking.** Ranking is organized as a [[multi-stage-ranking|cascade]], as [[how-web-search-answers-a-query|How a Web Search Engine Answers a Query]] shows with its funnel. Illustratively:

1. A cheap first stage, such as BM25 over the inverted index, selects perhaps a thousand candidates from millions of matches.
2. A second stage applies a learned model over hundreds of features to those candidates.
3. A final stage applies the most expensive model, such as a neural model that reads the query and the document text together, to the top few dozen.

Each stage reduces the candidate set for the next, so expensive computation is spent only on documents likely to be shown (Wang, Lin, and Metzler, 2011). A published instance shows the shape. Nogueira and Cho (2019, §2) re-rank the top 1,000 passages that BM25 retrieves, with a model that reads each query and passage together. Such a model is affordable only because the cheaper stage has already discarded almost every document. A first stage can also take the passages whose vectors are nearest the query's, as a [[text-embeddings-and-dense-retrieval|dense retriever]] does. Finding those vectors without comparing against all of them is the subject of [[vector-search|vector search]].

## Tail latency

Caching, tiers, pruning and staged ranking reduce the work a shard does, and none of them changes the fact that the broker waits for every shard. A query on a document-partitioned index is as slow as its slowest shard, and that turns rare delays into common ones. In the illustrative latency budget of [[how-web-search-answers-a-query|How a Web Search Engine Answers a Query]], each shard has about 50 milliseconds to find and score its candidates, and the merge cannot start until the last shard answers.

**Example (one hundred shards, each on time 99 percent of the time).** The query `jaguar` is sent to 100 shards, and each shard independently answers within its usual time 99 percent of the time. More than half of such queries are delayed by at least one slow shard. The query is on time only if all hundred shards are on time, with probability $0.99^{100} \approx 0.37$. So about 63 percent of queries wait for at least one straggler. The intuitive answer, 1 percent, is the delay rate of one shard, not of a query that needs all of them.

The title of Dean and Barroso's (2013) paper names the effect: the **tail at scale**. Temporary high-latency episodes that do not matter in a moderate-size system "may come to dominate overall service performance at large scale" (p. 74). Their sources are mundane. A machine may be shared with other work, a background daemon or a garbage collector may pause it, and queues in servers and switches amplify the variation (pp. 74–76). Each shard beyond what the index needs is another chance for a query to wait. The same arithmetic governs failures: Croft, Metzler, and Strohman (2010, §5.6.3, p. 159) note that the chance of at least one server failure rises as servers are added. Delays are also partly correlated. Dean and Barroso (2013, pp. 74–76) list contention for resources shared across machines, such as network switches and shared file systems, among the causes, and such a cause can slow many shards at once. The independent model is therefore an illustration rather than a prediction.

**The formal version.** The general form follows from the same reasoning. Let each of $S$ shards be slow with probability $p$, independently. The query escapes delay only if every shard is fast, which happens with probability $(1 - p)^S$, so

$$P(\text{query slow}) = 1 - (1 - p)^S.$$

For small $p$ this is close to $Sp$ while $Sp$ is small. The query is slow exactly when at least one shard is slow. The probability of that is at most the sum of the $S$ individual probabilities, $Sp$. It is at least $Sp$ minus the sum, over all $\binom{S}{2}$ pairs of shards, of the probability that both shards of the pair are slow, which is $\binom{S}{2}p^2$. To see the lower bound, let $K$ be the number of slow shards. When $K = 0$, $K - \binom{K}{2} = 0$. When $K \ge 1$, $K - \binom{K}{2} = K(3 - K)/2 \le 1$, since it equals 1 for $K = 1$ and $K = 2$ and is at most 0 from $K = 3$ on. So the indicator of the event $K \ge 1$ is at least $K - \binom{K}{2}$. Taking expectations gives $P(K \ge 1) \ge Sp - \binom{S}{2}p^2$, because the expected number of slow shards is $Sp$ and the expected number of slow pairs is $\binom{S}{2}p^2$. Finally $\binom{S}{2}p^2 = S(S-1)p^2/2 \le (Sp)^2/2$. So

$$Sp - \frac{(Sp)^2}{2} \;\le\; 1 - (1 - p)^S \;\le\; Sp.$$

With $S = 10$ and $p = 1/100$ the bounds are 0.095 and 0.100, and the exact value is 0.0956.

The probability passes one half when $(1 - p)^S = 1/2$. Taking logarithms gives $S \ln(1 - p) = -\ln 2$, so

$$S = \frac{\ln 2}{-\ln(1 - p)} \approx \frac{\ln 2}{p} \approx \frac{0.69}{p},$$

where the approximation uses $-\ln(1 - p) = p + p^2/2 + \cdots \approx p$ for small $p$. The exact values are 68.97 shards for $p = 1/100$, 692.8 for $p = 1/1{,}000$, and 6,931.1 for $p = 1/10{,}000$, that is, about 69, 693 and 6,931 (computed by `tools/experiments/foundations/scale_arithmetic.py`). In words: when one shard in a hundred is slow, about seventy shards are enough to delay half of all queries.

Dean and Barroso (2013, pp. 76–77) plot this curve for a server that usually answers in 10 ms but takes a second one time in a hundred. With 100 such servers, 63 percent of requests take more than a second, which matches the example above. Even if only one request in 10,000 is slow, a service with 2,000 servers sees almost one request in five take more than a second.

{{figure: fan-out.svg | Probability that a query waits for at least one slow shard, as the number of shards grows, for shards that are slow one time in a hundred, a thousand, and ten thousand. Notice that each curve crosses one half near 0.69/p shards: at about 69, 693 and 6,931. The two marked points are the cases Dean and Barroso highlight: 0.63 at 100 shards, and 0.18 at 2,000 shards even when only one response in ten thousand is slow.}}

Measurements from a real service agree in shape. Dean and Barroso (2013, pp. 76–77 and Table 1) report a Google service in which a root server fans a request out to a very large number of leaf servers. At the 99th percentile, a single randomly chosen leaf finishes in 10 ms, 95 percent of the leaves finish in 70 ms, and all of them in 140 ms. Waiting for the slowest 5 percent of leaves accounts for half of that 140 ms.

Two consequences follow for how such a service is measured and tuned. A server's typical latency says little about the service's. With 100 independent shards, the median query waits as long as one shard's 99.3rd-percentile response, since $0.993^{100} \approx 0.495$: half of all queries meet at least one shard slower than that (our arithmetic). Dean and Barroso accordingly report their measurements at the 99th and 99.9th percentiles. And the earlier remedies do not reach the tail. Dean and Barroso (2013, p. 76) note that caching does not directly address tail latency, except where the whole working set of an application fits in the cache.

### Remedies that accept redundancy

Dean and Barroso (2013, p. 74) treat slow machines the way fault-tolerant computing treats failed ones: they are not eliminated but worked around. The replicas that already exist for capacity and failures supply the means.

A **hedged request** sends a query to a second replica if the first has not answered within a short delay, and uses whichever answer arrives first. Waiting before hedging keeps the cost down. If the second request is sent only after the first has been outstanding longer than the 95th-percentile latency for its class, the extra load is about 5 percent. In a Google benchmark that read 1,000 values spread over 100 servers, hedging after 10 ms cut the 99.9th-percentile latency from 1,800 ms to 74 ms. It sent only 2 percent more requests (Dean and Barroso, 2013, p. 77). The technique works, they explain, because the source of a request's delay is often not the request itself but other forms of interference (p. 77). A **tied request** goes further: it is queued on two servers at once, and whichever starts first cancels the other. In a file-system benchmark with three replicas per chunk, a tied request after 1 ms cut the 99.9th-percentile read latency by 38 percent on a mostly idle cluster (p. 78, Table 2).

An idealized calculation shows why hedging gains so much. If the two replicas were slow independently, each with probability $p$, a hedged shard would be slow only when both were, with probability $p^2$. For $p = 1/100$ that is $1/10{,}000$, and the probability that a 100-shard query is slow falls from 0.63 to 0.01. Dean and Barroso (2013, p. 78) state the condition. These techniques are effective only when the cause of the delay does not affect several replicas at once, and the authors expect such uncorrelated causes to be common in large systems. To the extent that delays are correlated, the gain is smaller than the idealized one.

A **deadline** lets the broker return results without a shard that is too slow. It accepts some loss in recall for that query in exchange for a predictable response time. Dean and Barroso (2013, p. 79) describe Google's information retrieval systems as tuned to answer occasionally with "good-enough" results once an acceptable fraction of the corpus has been searched, while keeping such answers rare. They give the reason the loss is small. The chance that a particular leaf server holds the best result for a query is less than one in 1,000, and Google lowers it further by replicating the most important documents on several leaf servers. Their summary is that in large information retrieval systems "speed is more than a performance metric", because good results returned quickly are better than the best results returned slowly.

Slow machines and dangerous queries are handled across requests as well. Many of Google's systems create many more partitions than machines and move small partitions between machines to balance load. With about 20 partitions per machine, a system can shed load in steps of roughly 5 percent (Dean and Barroso, 2013, pp. 78–79). Intermediate servers can put a persistently slow machine on probation, still sending it shadow requests to see when it recovers (p. 79). And a root server can first send a request to one or two leaf servers, a **canary request**, before it sends it to thousands. If that server crashes or hangs while the canary is outstanding, the request is flagged as dangerous and not sent further, so one request that triggers a bug cannot take down every server at once (pp. 79–80). That is the failure Dean (2009) reported once a query reached thousands of in-memory backends.

## Keeping the index fresh

The index is also a snapshot. Between the crawl of a page and the moment the index containing it goes into service, the page may change. New pages appear that the index does not contain. How long that lag lasts depends on how the index is built.

The traditional approach rebuilds the index in large batches. The crawled collection is processed into a new index, and the new index replaces the old one in service. Replication makes the swap possible without downtime. Google updated its index about once a month in 1998 and 1999. Some replicas were taken offline, loaded with the new index, and returned to service (Dean, 2009, slide "Index Updates (circa 1998-1999)"). Manning, Raghavan, and Schütze (2008, §4.5, pp. 78–80) note that because the alternatives are complex, some large search engines adopt a strategy of rebuilding from scratch periodically. Batch rebuilding is simple and efficient. But every page in the index is at least as old as the most recent rebuild's crawl, and any later change waits for the next rebuild. For a news event, that is far too old.

Building the index is itself too large for one machine, and it meets the same unreliable parts as serving. Manning, Raghavan, and Schütze (2008, §4.4, pp. 74–77) describe index construction with MapReduce (Dean and Ghemawat, 2004). A master node splits the collection into pieces of 16 or 64 MB and hands them out as machines become free. Parsers emit (term, document) pairs, and inverters collect each range of terms into postings lists. A failed or lagging machine's piece is simply reassigned. Dean and Ghemawat (2004, §6.1) report that Google's production indexing ran as a sequence of five to ten MapReduce operations over more than 20 terabytes of documents. Manning and colleagues (§4.4, p. 77) add that one of those operations turned the term-partitioned output into the document-partitioned index that serving uses. Slow machines threaten a batch job the way they threaten a fan-out query. A few last tasks on slow machines, which Dean and Ghemawat call stragglers, hold up the whole operation. MapReduce answers with redundancy, much as a hedged request does. Near the end of an operation the master starts backup copies of the remaining tasks and takes whichever copy finishes first. In Dean and Ghemawat's measurements a sort took 44 percent longer with backup tasks disabled (§3.6 and §5.4).

Faster rebuilds shorten the lag but do not remove it. A standard remedy combines a large main index, rebuilt or merged periodically, with small indexes of recent documents that are updated continuously. A query is answered from both, and the small indexes are merged into the main one in the background. Manning, Raghavan, and Schütze (2008, §4.5) call this dynamic indexing with an auxiliary index, kept in memory, with deleted documents filtered out through an invalidation bit vector. Croft, Metzler, and Strohman (2010, §5.6.4, pp. 164–165) describe the same pair of techniques as index merging and result merging. **Logarithmic merging** refines the scheme. The engine keeps a series of indexes, each twice the size of the one before, and merges two only when they have the same size. Each posting is then rewritten once per level it passes through, not once per merge of the whole main index. The price is paid at query time. A query must now consult and merge several indexes, and collection-wide statistics become harder to maintain (Manning, Raghavan, and Schütze, 2008, §4.5, p. 80). Croft and colleagues give the same structure as geometric partitioning. [[index-construction|Index construction]] works both schemes through and measures them, and [[updating-an-index|updating an index]] derives the cost of every merge strategy and of deletion.

At web scale the lag of batch processing became the limiting cost. Peng and Dabek (2010, §1) explain why: after a partial recrawl, the batch passes must be run again over the whole repository, because new pages link to old ones. That makes the delay proportional to the size of the repository rather than the size of the update. Google's earlier system fed each day's crawl through about 100 MapReduce operations, and a document spent two to three days being indexed (§3.1). Percolator, the system they built instead, processes each document as it is crawled and has produced Google's web search index since April 2010 (§5). The average age of a document in search results fell by nearly half (§1). The gain was paid for in resources: the new system used roughly twice as many to process the same crawl rate (§3.1). Peng and Dabek also report it "essentially immune" to the stragglers that had troubled the batch system (§3.1). A few very slow operations no longer hold up the bulk of the work. Dean (2009, slide "1999 vs. 2009") had already put the change in Google's update latency over the decade at months to minutes.

Freshness also depends on the crawler, since a page cannot be indexed until it has been fetched again. Different parts of the collection change at different rates: a news site's home page many times a day, an academic paper hardly ever. Deciding how often to revisit each page under a fixed budget of fetches is a central problem in [[web-crawling|web crawling]], and [[crawl-freshness|freshness and recrawling]] derives the optimal revisit rates. Recency as a ranking signal for queries about new events is treated in [[how-web-search-answers-a-query|How a Web Search Engine Answers a Query]].

## The same ideas at smaller scale

Open-source search servers apply the same architecture on a small scale. In Elasticsearch, as its documentation describes it (pages "Clusters, nodes, and shards" and "Near real-time search", accessed 20 December 2026):

- an index is subdivided into shards, each "a self-contained Lucene index containing a subset of the documents";
- a replica shard is a copy of a primary shard, kept on another node against hardware failure;
- any node can forward a client's request to the nodes that hold the relevant shards;
- new documents are written to new segments, each "similar to an inverted index", which become searchable at a periodic refresh.

New segments play the part of the small auxiliary indexes of dynamic indexing (Manning, Raghavan, and Schütze, 2008, §4.5). A segment is not a shard: each shard is a complete Lucene index, and its segments are pieces of that index. An organization indexing a few million documents may need only a few machines. It still decides how many shards to use, how many replicas to keep, how fresh the index must be, and whether to compute collection statistics per shard or globally. Croft, Metzler, and Strohman (2010, §5.7.5, p. 180) note that a single modern machine "can handle a surprising load, and is probably enough for most tasks". Whether one machine suffices is the first thing to check.

What does not carry over from the web is the volume of behavioral data and the link graph. Those differences shape ranking more than infrastructure, and they are the subject of [[enterprise-personal-and-product-search|enterprise, personal, and product search]].

## Terms used on this page

- **Shard**: one piece of a document-partitioned index, a complete index over a subset of the documents.
- **Replica**: a copy of a shard on another machine, for capacity and for failures.
- **Broker** (aggregator): the machine that sends a query to the shards and merges their results.
- **Document partitioning** (local index organization): each machine indexes a subset of the documents.
- **Term partitioning** (global index organization): each machine holds the complete postings lists of a subset of the terms.
- **Fan-out**: the number of machines one query is sent to.
- **Tail latency**: the latency of the slowest requests, reported at a high percentile such as the 99th.
- **Straggler**: a machine or task far slower than the rest, which holds up a fan-out query or a batch job.
- **Hedged request**: a second copy of a request, sent to another replica after a short delay; the first answer wins.
- **Tiered index**: an index divided by expected quality, whose lower tiers are read only when the first returns too few results.
- **Safe optimization**: a speed-up guaranteed to give the same results as the unoptimized computation.

## Worked problems

These problems are posed on this page's envelope calculation, its shard experiment and its tail-latency model, with the same illustrative hardware figures. The reference-pass block of `scale_arithmetic.py` recomputes every number.

**Problem 1 (ten billion documents).** Repeat the envelope calculation for $10^{10}$ documents of the same kind, with 64 GB of memory per machine for the index, a peak of 20,000 queries per second, and 250 queries per second per copy of the shard set. Find the number of shards, replicas and machines for a positional index at four times the variable-byte size, with one spare replica.

*Solution.* The index needs 91 shards and 81 replicas, which is 7,371 machines.

- Postings: $10^{10} \times 125 = 1.25 \times 10^{12}$.
- Variable byte codes on gaps: $1.25 \times 10^{12} \times 9.28 / 8 = 1.45 \times 10^{12}$ bytes, or 1,450 GB.
- Positional index at four times that: 5,800 GB.
- Shards: $5{,}800 / 64 = 90.6$, so 91.
- Replicas: $20{,}000 / 250 = 80$, and 81 with the spare.
- Machines: $91 \times 81 = 7{,}371$.

The collection grew tenfold and the traffic twofold, and the machine count grew by a factor of $7{,}371 / 410 \approx 18$, close to the product of the two, 20. It falls short of 20 because of rounding: 580 GB needed 10 shards where 9.06 would have filled exactly, and the spare replica is one in both cases. The assumption that a copy of the shard set still answers 250 queries per second when it has 91 shards and not 10 is the weakest part of the estimate. More shards mean more results to merge and more chances of a slow shard, which Problem 5 computes.

**Problem 2 (how many spares).** In the page's 410-machine design, find the share of capacity in use at peak, the capacity left after two replicas of the shard set fail, and the number of machines needed to survive two such failures at peak.

*Solution.* At peak the design runs at 97.6 percent of capacity; two failures leave it 250 queries per second short; surviving them takes 42 replicas, 420 machines.

- Capacity with 41 replicas: $41 \times 250 = 10{,}250$ queries per second. The peak of 10,000 is $10{,}000 / 10{,}250 = 97.6$ percent of it.
- With one replica down: $40 \times 250 = 10{,}000$, exactly the peak. That is what "one spare" buys.
- With two down: $39 \times 250 = 9{,}750$, short by 250.
- To serve the peak with two down, $r - 2 \ge 40$, so $r = 42$ replicas and $10 \times 42 = 420$ machines.

A replica of the shard set here means one machine for each of the 10 shards. A single machine failing removes one shard's copy, and the load balancer can still use the other nine machines of that replica for their own shards. The count above is therefore the worst case, in which the failures are counted against one shard: every shard needs 40 working copies, so every shard needs 42 machines to survive two failures among its own.

**Problem 3 (the size of one postings list).** In the billion-document collection, a term occurs in 5 percent of the documents, scattered at random. Find the size of its docID list under a variable byte code, and compare it with the size the collection-wide average of 9.28 bits per posting would predict.

*Solution.* The list takes about 50.1 MB, against 58 MB predicted by the average, because nearly all of its gaps fit in one byte.

- Postings: $0.05 \times 10^{9} = 5 \times 10^{7}$. The mean gap is $1/0.05 = 20$.
- A second byte is needed for a gap of at least 128, which has probability $(1 - 0.05)^{127} = 0.95^{127} \approx 0.0015$. Longer codes are negligible.
- Bytes per posting: $1 + 0.0015 = 1.0015$. The list takes $5 \times 10^{7} \times 1.0015 \approx 5.01 \times 10^{7}$ bytes, 50.1 MB.
- At the average rate: $5 \times 10^{7} \times 9.28/8 = 5.8 \times 10^{7}$ bytes, 58 MB.

With the page's two-term example this gives one term below the average of 1.16 bytes per posting and two above it: 1.0015 bytes for a term in 5 percent of documents, 1.28 for a term in 1 percent, and 1.88 for a term in 0.1 percent. A variable byte code cannot go below one byte per posting, however short the gaps. Bit-level codes such as the gamma code, described in [[index-compression|index compression]], do not have that floor.

**Problem 4 (the idf error of a shard, in general).** A term occurs in $\text{df}$ of the $N$ documents, and $\text{df}_s$ of them are on a shard that holds $N/S$ documents. Derive the difference between the shard's idf and the global idf. Evaluate it for a term in four stories with eight shards when the shard holds one, two or all four of them, and for a term in 800 stories when the shard holds 110 or 90.

*Solution.* The difference is $\log_{10}\dfrac{\text{df}}{S \cdot \text{df}_s}$, which does not depend on $N$ and is zero exactly when the shard holds its fair share, $\text{df}_s = \text{df}/S$.

The shard computes $\log_{10}\dfrac{N/S}{\text{df}_s}$ and the whole collection gives $\log_{10}\dfrac{N}{\text{df}}$. Subtracting,

$$\log_{10}\frac{N}{S \cdot \text{df}_s} - \log_{10}\frac{N}{\text{df}} = \log_{10}\left(\frac{N}{S \cdot \text{df}_s} \cdot \frac{\text{df}}{N}\right) = \log_{10}\frac{\text{df}}{S \cdot \text{df}_s}.$$

| $\text{df}$ | $S$ | $\text{df}_s$ | Fair share $\text{df}/S$ | Error |
|---|---|---|---|---|
| 1 | 8 | 1 | 0.125 | $\log_{10}(1/8) = -0.903$ |
| 2 | 8 | 1 | 0.25 | $\log_{10}(2/8) = -0.602$ |
| 4 | 8 | 1 | 0.5 | $\log_{10}(4/8) = -0.301$ |
| 4 | 8 | 2 | 0.5 | $\log_{10}(4/16) = -0.602$ |
| 4 | 8 | 4 | 0.5 | $\log_{10}(4/32) = -0.903$ |
| 800 | 8 | 110 | 100 | $\log_{10}(800/880) = -0.041$ |
| 800 | 8 | 90 | 100 | $\log_{10}(800/720) = +0.046$ |

The first two rows are the two cases worked by hand in the section on local statistics, 0.90 and 0.60 in size. The formula explains the table of measurements. A shard that contains a rare term at all holds at least one document with it, which is already more than the fair share when $\text{df} < S$. So on every shard where a rare term occurs, the local idf is too small, by at least $\log_{10}(S/\text{df})$. For a frequent term the count on a shard varies around the fair share by a small fraction of it, and the error is the logarithm of a ratio near 1. A shard where the term does not occur at all has no idf for it. The experiment accordingly compares only shards where the term occurs.

**Problem 5 (fan-out for the two designs).** Each shard is slow one time in a hundred, independently. Find the share of queries delayed in the page's 10-shard design and in the 91-shard design of Problem 1, the share in the 91-shard design with ideal hedging, and the largest number of shards for which fewer than one query in ten is delayed.

*Solution.* The shares are 9.6 percent with 10 shards and 59.9 percent with 91; ideal hedging brings the 91-shard figure to 0.9 percent; and 10 is the largest shard count that keeps the share under one in ten.

- 10 shards: $1 - 0.99^{10} = 0.0956$.
- 91 shards: $1 - 0.99^{91} = 0.599$.
- Hedged, 91 shards: a shard is slow only if both of its replicas are, with probability $0.01^2 = 10^{-4}$, so the share is $1 - 0.9999^{91} = 0.0091$. Like the idealized hedging calculation in the section on remedies, this assumes the two replicas are slow independently.
- One in ten: $1 - 0.99^{S} < 0.1$ means $0.99^{S} > 0.9$, so $S < \ln 0.9 / \ln 0.99 = 10.48$. Ten shards give 0.0956 and eleven give 0.1047.

The tenfold collection of Problem 1 therefore changes the character of the service, not only its size. With the same machines, six queries in ten now wait for a straggler, and a remedy such as hedging stops being optional.

## A predictable engine from unpredictable machines

A search engine at scale runs many copies of pieces of the one pipeline that [[search-engine-architecture|The Architecture of a Search Engine]] describes, on machines that fail and stall, and it must return, quickly, the ranking one machine would have computed. The billion-document envelope showed that size sets the shards and load sets the replicas. Every later step came from what that grid of machines cannot promise. A shard sees only its own documents, so the statistics that make its scores comparable are computed for the whole collection in the background. Machines fail, so replicas made for capacity double as spares. A query must wait for every shard, so the rare stall of one machine becomes the common delay of the service. The remedies are redundancy and a deadline: a hedged request, a backup task, a good-enough answer. Exactness is kept where a proof makes it cheap, as with safe skipping and shared statistics. It is traded deliberately where waiting would cost more, as with tiers and deadlines. Freshness is bought the same way, with resources: incremental indexing nearly halved the average age of Google's results for roughly twice the resources. A design that waits for its slowest part, or assumes no part will fail, grows slower and less reliable with every machine it adds. One that plans for both does what Dean and Barroso (2013, p. 74) ask of large services, which "need to create a predictably responsive whole out of less-predictable parts".

Other pages take each part further. [[federated-search|Federated search]] proves when merged shard rankings equal a single index's. [[caching-in-search-engines|Caching in search engines]] derives the hit rate of a cache under a Zipf law and what expiry costs. [[dynamic-pruning-with-maxscore-and-wand|Dynamic pruning with MaxScore and WAND]] proves that safe skipping returns the exact top $k$, and [[multi-stage-ranking|multi-stage ranking]] builds the cascade. [[updating-an-index|Updating an index]] derives the cost of every merge strategy. [[search-applications|Search Applications]] shows what changes when the same machinery serves tasks other than a typed query, from filtering a news stream to answering a question directly.

## References

- Baeza-Yates, R., Gionis, A., Junqueira, F., Murdock, V., Plachouras, V., and Silvestri, F. (2007). The impact of caching on search engines. In *Proceedings of SIGIR 2007*, 183–190. Abstract only read; the page cites it only for the two levels of caching analyzed.
- Barroso, L. A., Dean, J., and Hölzle, U. (2003). Web search for a planet: The Google cluster architecture. *IEEE Micro*, 23(2), 22–28.
- Broder, A. Z., Carmel, D., Herscovici, M., Soffer, A., and Zien, J. (2003). Efficient query evaluation using a two-level retrieval process. In *Proceedings of CIKM 2003*, 426–434. Abstract only read; the adjustable threshold is cited from the earlier version of this page and not rechecked.
- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, §2.3.5 (p. 26), §§5.6.3–5.6.4 and 5.7.3–5.7.6 (pp. 158–182). Addison-Wesley. Cited from the authors' PDF edition.
- Dean, J. (2009). Challenges in building large-scale information retrieval systems. In *Proceedings of WSDM 2009*, 1. Keynote talk; cited from the published slides, by slide title.
- Dean, J., and Barroso, L. A. (2013). The tail at scale. *Communications of the ACM*, 56(2), 74–80.
- Dean, J., and Ghemawat, S. (2004). MapReduce: Simplified data processing on large clusters. In *Proceedings of OSDI 2004*, 137–150.
- Elastic. Clusters, nodes, and shards; Near real-time search. *Elasticsearch documentation*, elastic.co/docs. Accessed 20 December 2026.
- Fagni, T., Perego, R., Silvestri, F., and Orlando, S. (2006). Boosting the performance of Web search engines: Caching and prefetching query results by exploiting historical usage data. *ACM Transactions on Information Systems*, 24(1), 51–78. Abstract only read.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 2.4.2, 4.4, 4.5, 5.3, 7.1–7.2 and 20.3, Tables 4.2 and 5.6. Cambridge University Press. Cited from the online edition (2009).
- Moffat, A., Webber, W., Zobel, J., and Baeza-Yates, R. (2007). A pipelined architecture for distributed text query evaluation. *Information Retrieval*, 10(3), 205–231.
- Nogueira, R., and Cho, K. (2019). Passage re-ranking with BERT. arXiv:1901.04085.
- Peng, D., and Dabek, F. (2010). Large-scale incremental processing using distributed transactions and notifications. In *Proceedings of OSDI 2010*, 251–264.
- Tonellotto, N., Macdonald, C., and Ounis, I. (2018). Efficient query processing for scalable web search. *Foundations and Trends in Information Retrieval*, 12(4–5), 319–500. Not read for this page; cited from the earlier version of this page.
- Wang, L., Lin, J., and Metzler, D. (2011). A cascade ranking model for efficient ranked retrieval. In *Proceedings of SIGIR 2011*, 105–114. Not read for this page; cited from the earlier version of this page.
