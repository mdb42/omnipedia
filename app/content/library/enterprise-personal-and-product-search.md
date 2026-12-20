---
title: Enterprise, Personal, and Product Search
summary: Three settings of ad hoc search with few of the links and clicks that web ranking uses. Enterprise search on IBM's intranet and six enterprise websites, where anchor text helped most and link votes helped little; permissions as a filter, with the cost of checking them after ranking (late binding) worked out for a contractor who may read one match in twenty, and the statistics that leak when the filter comes last. Personal search as re-finding by date, sender and orienteering. Product search over catalog records: query words read as attributes, facet counts on an invented twelve-item catalog, ranking toward a purchase, and relaxing a query for six jackets.
tags: information retrieval, enterprise search, personal search, e-commerce search
parent: information-retrieval-foundations
---

Enterprise, personal and product search lack much of the web's link and click evidence, and each moves work from ranking to exact constraints. In an organization, permissions decide what may be shown, never what is relevant. Checked one by one after ranking (late binding), filling a page of 10 takes on average 10 divided by the readable fraction checks, if readable documents are scattered independently of score. For a searcher allowed one match in twenty, that is 200 checks, 311 at the 95th percentile. Shared statistics can leak what a searcher cannot read. Personal search is largely re-finding by dates, senders and filters. Product search reads query words as attributes, and a facet's counts ignore its own selection. Limits: the catalogs are invented; each study observes one organization or system.

An employee types `travel policy` into the company intranet and gets forty results. Among them are three drafts of the policy, a slide deck that mentions it, a former employee's notes, and the current version in sixth place. The same person finds a restaurant on the web with one query. The example is invented, but the experience is not rare. From observing many Australasian organizations, Hawking (2004, §1) judged very poor enterprise search to be "the norm". The web engine ranked the restaurant with evidence the intranet does not produce. Other sites link to the restaurant in words that name it, and many earlier searchers clicked the result that satisfied them. A laptop's files and a store's catalog lack the same evidence in other ways. The intranet's documents are written to disseminate information, not to attract readers, so few of its links vote for quality (Fagin et al., 2003, §2). Its queries, like the web's, have a heavy tail of rare ones (§5.1); with far fewer searchers, a rare query leaves little trail of clicks. What the intranet has instead is structure the web lacks: who may read each document, which repository is official, and when each version was written.

**Enterprise search** is search over an organization's own information. Hawking (2004, §1) includes the organization's external website, its intranet, and its other electronic text, such as email, database records and documents on file shares. **Personal search** covers one person's email, files and visited pages, on a device or in an account. **Product search** ranks the records of a store's catalog for shoppers. All three are settings of ad hoc search in the sense of [[search-applications|Search Applications]]: an explicit query, a temporary need, a ranked list. That page splits the settings by what a miss costs. This one examines the evidence each setting offers in place of links and crowds, and the exact constraints each adds. Each also adds exact constraints, and they fail in their own ways: a document shown to someone not allowed to read it, a shoe count that reads zero when two shoes would match.

This page assumes [[search-applications|Search Applications]] and [[how-web-search-answers-a-query|How a Web Search Engine Answers a Query]], which gives the web's ranking evidence. It also assumes the distinction between data retrieval and information retrieval in [[what-is-information-retrieval|What Information Retrieval Is]]. It is the home of the distribution of late-binding checks, the facet-counting rule worked on the twelve-item catalog, and the relaxation example of six jackets. It follows the original studies. For intranets these are Fagin and colleagues (2003) and Hawking (2004); for access control, Bailey, Hawking and Matson (2006) and Büttcher and Clarke (2005). For personal search they are Dumais and colleagues (2003), Teevan and colleagues (2004, 2007) and Elsweiler and Ruthven (2007). For product search they are Hearst (2006), Sorokina and Cantú-Paz (2016) and Tsagkias and colleagues (2020).

## Enterprise search: an intranet is not a small web

An intranet is built from the same pages and links as the web, and the web's ranking methods do not carry over intact. Fagin and colleagues (2003) studied IBM's intranet, which spread over at least 7,000 hosts. Their crawler found links to about 50 million unique URLs, the vast majority of them dynamic pages giving access to databases, and fetched about 20 million (§2.1). After duplicate elimination, about 4.6 million distinct pages remained (§2.1). The authors explain the difference from the web by who writes the pages and why, and they state it as four "axioms" (§2):

- Intranet documents are often created to disseminate information, not to attract and hold readers. Nobody profits from ranking first, so nobody builds hubs of links on a topic. Link-analysis methods such as HITS and PageRank "tend to be less effective".
- A large fraction of queries have a small set of correct answers, often one, and those answer pages "do not usually have any special characteristics". A query such as "I forgot my intranet password; how do I reset it?" has one right page. A ranking that returns ten reasonable pages without that one has failed.
- Intranets are "essentially spam-free". Heuristics that spammers would exploit on the web, such as anchor text, in-degree and URL depth, become safe to use.
- Large portions of intranets are not built to be searched. They are reached through portals and database interfaces. Lotus Domino servers at IBM exposed a separate URL for every combination of open and closed sections of a document, so one document had exponentially many URLs.

The link graph showed the first axiom in its shape. On the web, the largest strongly connected component holds roughly 30 percent of the pages. On IBM's intranet it held about 10 percent, and only about 5 percent of the PageRank mass (§2.1). The authors conclude that PageRank there separates the very important pages from the rest but "probably does not offer finer distinctions" among the rest.

### What an intranet's links still say

Few links on an intranet vote for quality, yet the links that exist still describe their targets. Fagin and colleagues built three indexes: one of content, one of titles and meta-tag keywords, and one of the anchor text of links pointing to each page. They combined these with seven other heuristics by rank aggregation (§3, §4). They took two sets of queries from IBM's logs: the 200 most frequent, and 150 of median frequency. They then located the correct answers by hand, keeping 131 and 82 queries whose answers had been crawled (§5.1). Their measure is the share of queries with a correct answer by rank n, which they call recall at n (§5.2). Anchor text mattered most, except at rank 1 for the frequent queries, where the title index helped more (29.2 against 24.0 in Table 1). For the frequent queries, adding anchor text to the best combination without it raised the share of queries answered in the top 20 by over 87 percent, "essentially doubling the recall performance" (§5.3). The title index raised the share answered at rank 1 by nearly 30 percent. In-degree, URL depth and the URL-type discriminator, safe from spam, still "appear ineffective" on IBM's intranet (§5.3). PageRank, by contrast, was "uniformly good", though modestly: its value, the authors judge, lay "more in nudging the ranks of the good pages further" than in bringing them into the top 20 (§5.3). They conclude that such global analysis is "still helpful, though not sufficient" on its own (§6).

Hawking (2004, §4.3–4.4) tested the same kinds of evidence on the websites of six organizations, ranking each kind of text alone with BM25 for navigational queries. Anchor text beat page content in five of the six. The exception was Australia Post, the smallest collection at 2,088 documents. The advantage of anchor text grew roughly with the logarithm of the collection's size. Hawking offers a hypothesis for that, which he leaves untested. In a small collection few pages match a query, so the right one is rarely displaced. In a large one many pages match, while the links to an entry page keep accumulating.

The mechanism behind both results is the one [[how-web-search-answers-a-query|How a Web Search Engine Answers a Query]] gives for anchor text on the web. Other authors name a page in the words searchers use. On an intranet no one games those words, which is what the third axiom adds.

### Many repositories, many formats

Much of an organization's text lies outside its intranet, in databases, file shares and email (Hawking, 2004, §1, §2.5). Hawking (2004, §2) quotes the requirements Abrol and colleagues listed for a "business portal". It must reach file systems, web servers, Lotus Notes, Microsoft Exchange, content management systems and relational databases. It must index many document formats and languages. It must respect access rights, "typically at the document level". His third scenario shows what the mixture does to ranking (§2.3). A project manager in an oil company searches `Black Gold stuck pipe` for wells where drilling stuck. The reports she needs sit in a database, in email messages, in spreadsheets on a shared drive, and in OCR-ed text files. They describe the problem in many different words.

A ranking function designed and tuned on one kind of document may then be biased for or against the others (§3.2). A database may hold records of nearly constant length, while word-processing documents vary widely. Some kinds carry links and others do not. The dot points of slides and the cells of a spreadsheet use language differently from the paragraphs of a letter. One approach Hawking considers is to split the collection into homogeneous parts and merge their rankings. He notes that merging "seldom attains the performance of search over a single unified collection" (§3.2). Choosing which sources to ask and merging their answers is the problem of [[federated-search|Federated Search]].

The language of an organization adds its own difficulty. Fagin and colleagues (2003, §5.4) found most of IBM's intranet queries "jargon-heavy", full of acronyms and abbreviations. The right answer was often specific to a site, a country or a division that the searcher did not name. Hawking (2004, §2.2) expects the opposite pressure in one of his scenarios: employees searching their own intranet may have fewer problems of language mismatch than outside visitors, "because employees are indoctrinated in the company's way of doing things". Both can hold: the employee and the intranet share a vocabulary that no general dictionary contains. Spelling correction "moderated" by the organization's own corpus is one of the web's features that Hawking finds applicable inside it (§2).

## What enterprise ranking can use instead

With links voting weakly and most queries rare, enterprise ranking turns to evidence that the organization's own structure provides. Fagin and colleagues and Hawking point to five kinds:

- **Titles, metadata and anchor text.** On IBM's intranet these were "extremely valuable" (Fagin et al., 2003, §5.3). The compact title and anchor indexes were roughly 5 and 10 percent of the size of the content index.
- **The source of a document.** Hawking (2004, §3.3) suggests that a personal portal may "upweight or downweight results from certain sources". Fagin and colleagues considered favoring hosts such as those the chief information officer maintains (§4.3). The official policy repository can outrank a personal folder.
- **The searcher's context.** At IBM the right answer to `printers` or `hiking` depended on the searcher's site or country (Fagin et al., 2003, §5.1, §5.4). Hawking (2004, §3.6) names location, user profile, recent searches and the task as context worth representing.
- **Recency.** For a newly recruited sales manager who types a customer's name, Hawking (2004, §2.5) envisages a better ranking "in which recency may well be a key component".
- **The few frequent queries.** The 200 most frequent queries made up roughly 39 percent of all queries to IBM's intranet engine. The authors infer that "there is much to be gained" by answering the top few queries accurately (Fagin et al., 2003, §5.1). On this page's reading, a set that small could even be curated by hand, pinning the right page to each query.

Back to `travel policy`. In this invented case, source weighting would put the official repository ahead of the former employee's notes, and recency would put the current version ahead of the three drafts. The title index would match the policy's own name. None of these signals needs a vote from a link or a click from a crowd.

Enterprise search also asks for people, not documents. Hawking's fourth scenario intersects staff lists with web pages and email to find people with relevant expertise (2004, §2.4). That is the task of **expert finding**, which [[search-applications|Search Applications]] treats as ad hoc search over people.

Evaluation is hard for the same reasons ranking is. A test collection would need the near-complete holdings of real organizations and realistic needs over them, an undertaking "fraught with legal and political difficulties" (Hawking, 2004, §3.1). The organization's own query logs are the obvious substitute, but Hawking judges that looking at them "is likely to be fruitless": "search failures quickly discourage staff from attempting to use the system" for what it cannot do (§3.1). A log shows the needs the engine already serves. Fagin and colleagues' correct answers took hand searching and browsing, by experimenters who all worked at IBM (2003, §5.1; Hawking, 2004, §4.2). The TREC Enterprise track met the same obstacle: since no organization would open its intranet to public distribution, its first collection was a crawl of the World Wide Web Consortium's public sites, 331,037 documents, most of them email (Craswell, de Vries and Soboroff, 2005, §1).

## Access control: deciding what may be shown

Ranking decides the order; an organization also decides who may see each document. An enterprise engine must show each searcher only what that searcher may read. Two people issuing the same query may see different documents because their privileges differ (Hawking, 2004, §2, listing the requirements of Abrol and colleagues). Bailey, Hawking and Matson (2006, §1) call enforcing the permissions prevailing at search time **document-level security**. They distinguish it from **collection-level security**, which grants or denies a whole repository at once. A permission check answers one question, whether this searcher may see this document. It says nothing about whether the document is relevant. A good ranking can put an unreadable document first, and a permitted document gets no credit for being permitted. Permissions therefore act as a filter on the ranked list. On this page's reasoning, the filter must act before anything is displayed, since a title or a snippet can disclose a forbidden document's content. The question is where in the pipeline to apply it.

There are two places. The engine can record each document's access control list in its index and restrict the query itself to documents the searcher may read. It can instead retrieve without regard to permissions and check each candidate before display, until the page is full. In enterprise-search practice the first is called **early binding** and the second **late binding**. ServiceNow's AI Search documentation, for example, defines early binding as security filters incorporated "into the search query" and late binding as an implementation that "post-filters search query results". Real systems mix the two: that one uses early binding by default and falls back to late binding for permission rules its query filters cannot express, or after an error. The names can also be read as *when* permissions are captured, at indexing or at display; that is the separate question of **staleness**, and the two readings come apart, as the examples below show. Bailey, Hawking and Matson do not use the names. Their filtering algorithm runs after retrieval (§4), and they describe two ways of answering its checks (§5). Funnelback crawled file shares together with their access control lists and checked its cached copy. Its answers were therefore only as current as its last crawl (§5.2). Sytadel, a content management system, filtered results through its own security service, so a change in permissions showed in the very next search (§5.1). Funnelback thus captured permissions at crawl time but filtered after retrieval. The trade is between staleness, permissions that may be out of date, and time spent checking. Enterprises, in the authors' experience, want permission changes applied at once, and "people generally have a poor understanding of the costs of having zero security staleness" (§5.3).

In their model a search is acceptable only if the time allowed covers the checks plus fixed overheads (§3.3, equation 1). Filling a page takes, on average, the number of results wanted divided by the visibility density, the fraction of matches the searcher may read. That many checks are made, each taking the average check time. Their worked case allows one second, of which 0.25 seconds is overhead. With 10 results and four documents in five visible, each check must then take 0.06 seconds or less. They measured both kinds of check (§6.3, §6.4). Checking cached lists on the search server took about 0.11 milliseconds per document, in a 10,000-document test collection. A query to a directory server on another machine on the same network took 6.4 milliseconds. At that rate, at best 157 candidates can be checked in a second.

### How many checks fill a page

Under late binding the number of checks depends on how much of the collection the searcher may read. If only a fraction of candidates pass the check, each readable result costs, on average, the reciprocal of that fraction in checks. Bailey and colleagues' model charges that mean, $10/a$ for a page of 10; the distribution around it, below, is this page's.

**The formal version.** Suppose a searcher may read a fraction $a$ of the documents that match a query, and that readable documents are scattered through the ranking independently of score. The fraction $a$ is what Bailey and colleagues (2006, §3.3) call the visibility density. Each candidate then passes its check with probability $a$, independently. To fill a page of 10 results, the system checks candidates one at a time until 10 have passed. The number checked follows a negative binomial distribution with mean $10/a$.

The mean comes from adding ten waits. Starting after one readable result, the number of candidates checked up to and including the next readable one is $j$ with probability $(1 - a)^{j - 1}a$: $j - 1$ failures, then a success. That is a geometric distribution, and its mean is $1/a$. The total for a page is the sum of ten such waits, one for each readable result. Means add, so the total has mean $10/a$. The waits are independent, so their variances, $(1 - a)/a^2$ each, add as well, to $10(1 - a)/a^2$. The total equals $m$ exactly when the $m$-th candidate is readable and 9 of the $m - 1$ before it are, which has probability

$$P(m) = \binom{m - 1}{9} a^{10} (1 - a)^{m - 10}, \qquad m \ge 10.$$

**Example (a contractor's page).** A contractor may read one matching document in twenty, so $a = 0.05$. About two hundred candidates must be checked to fill one page of 10, since $10 / 0.05 = 200$. The table gives the means and the 95th percentiles of the distribution above (computed exactly, not simulated, by `tools/experiments/foundations/product_search.py`; means rounded to whole candidates):

| Readable fraction $a$ | Candidates checked, mean | 95th percentile |
|---|---|---|
| 0.9 | 11 | 13 |
| 0.5 | 20 | 28 |
| 0.2 | 50 | 76 |
| 0.05 | 200 | 311 |

An employee who may read most of the collection costs one or two extra checks per page. The contractor costs about two hundred, and occasionally more than three hundred. At Bailey and colleagues' measured 6.4 milliseconds a check against another server, the contractor's average page needs more checks (200) than fit into a second (157). The users with the narrowest permissions get the slowest searches, and the ranking must retrieve deep enough to supply them.

The same arithmetic explains a choice in Bailey and colleagues' filtering algorithm (§4). By default it asks the engine for twice the page size divided by the visibility density, and asks again from a later offset when those do not fill the page. The paper gives the factor of two without a reason; on this page's model it is twice the mean. At $a = 0.2$ it is 100 candidates, which fill a page with probability 0.9977; at $a = 0.05$ it is 400, above the 99th percentile of 371 (Worked problems).

Most searchers are not contractors. Bailey and colleagues report that most organizations make most of their information available to everyone, so visibility density is "typically high" (§5.3). The exceptions are few and closely held, such as private human resources information. They advise sizing a system for the average density of the tenth of users with the least access, not for the average user (§5.3). The average user hides the worst case. Two further costs come from habits learned on the web (§5.3). Users expect a count of results and a link to page 4. An exact count means checking every match, not only enough for one page. In their test collection, by 10,000 potential matches that multiplied query time by up to an order of magnitude (§6.2). They conclude that organizations can cut the cost in four ways (§7). Documents can be arranged so that most checks are made per collection; exact counts can be given up; and checks can be cached, batched or made by hierarchy. Where possible, one portal can serve both access and search, as Sytadel does, so checks are internal and never stale; with collection-level security, they call it "by far the most efficient" arrangement.

### Statistics that leak what a searcher cannot read

Filtering after ranking hides the forbidden documents, but they may still have shaped the scores. Büttcher and Clarke (2005) studied a file system search engine with one index for all users (§1). Their first implementation, **postprocessing**, filters each ranked list by the user's file permissions, as late binding does, and computes term statistics such as document frequency over every file (§5). They show that a user can then work out how many files contain a term, including files the user cannot read (§5). The user creates files of their own, issues queries, and watches the scores. If scores are hidden, the rank of the user's own files among the rest still gives a close approximation (§5.2). Their worked case comes within 2.1 percent, and 0.6 percent after a refinement. They give an example of the stakes. An industrial spy who tracks how many files mention particular chemical compounds can learn which ones a secret process uses "without reading any files" (§5). With phrase queries, the whole text of a file can be rebuilt one word at a time (§5.3).

Their second implementation, which they call **query integration**, is early binding in the sense of where the filter runs. Each term's postings are cut down to the files the user may search, and every statistic is computed from what remains (§6). It reads the permissions current when the query arrives, so it has no staleness; with Funnelback, this shows the two readings of the binding names coming apart. Two users then see different idf values for the same word. That is the cost of making nothing in a result depend on an unreadable document. The permission still does not count as evidence of relevance. It decides which documents the statistics are computed over. They tested both approaches on 528,155 files (§7). Once optimized, the integrated approach ran between 39 percent faster (one file in ten visible) and 17 percent slower (all visible) than filtering afterward (§8, §9). [[search-at-scale|Search at Scale]] puts access rights in the key of a result cache, since a result depends on who asks. Keeping permissions in an index has a cost of its own: the index must follow every change. Büttcher and Clarke note that with per-user indexes, "even a single chmod operation" making a private file public would trigger many index updates (§1). Their setting is a multi-user file system, not a corporate intranet. On this page's reading, the leak applies wherever one index serves users with different rights and shares its statistics.

## Personal search: finding again what one has seen

An organization's collection has thousands of readers and few links. A personal collection has one reader and almost no links, and that reader has usually seen the item before. Dumais and colleagues (2003) built Stuff I've Seen (SIS), a unified index of everything a person had seen on their computer: email, web pages, documents, calendar items. They deployed it to 234 people at Microsoft for six weeks in 2002 ("SIS Evaluation"). Because the person had seen each item, the interface could offer cues a web engine cannot: date, author, thumbnails and previews. Users could sort by any column and filter by type, date or person ("User Interface").

The logs show people reaching for those cues through the interface far more than through the query box ("Query Characteristics"). The users ran more than 8,200 queries, averaging 1.59 words. Only 7.5 percent used Boolean operators, phrases or fields typed into the query box, while 48 percent used a filter from the interface. A quarter of the queries contained a person's name. Half the users started with results sorted by date and half by an Okapi best-match rank ("Rank vs. Date Sort"). Across all users, 5,037 queries were viewed sorted by date and 2,038 by rank. Users who started with date sort mostly kept it, a reliable difference. Those who started with rank sort viewed 1,975 of their queries by date and 1,530 by rank, a difference that was not statistically reliable. The authors conclude that date and people's names "provide rich contextual cues for retrieval, while standard ranking functions seem less important" for personal information ("Summary and Future Work").

**Example (a spreadsheet a colleague emailed last spring).** Someone looking for that spreadsheet remembers its sender, roughly when it came, and that it was a spreadsheet. A query on its subject may match dozens of messages. Filtering by sender and type and sorting by date reaches it in a few steps without any ranking by text. Each cue the person supplies is an exact constraint, and the ranking has little left to do.

Recency carries real evidence about what will be wanted, with a long tail ("Opening Items from the Search Results"). Of the items SIS users opened, 6.6 percent had first been seen that day, 21.9 percent within the week, 45.9 percent within the month, and 89.4 percent within the year. Items up to eight years old were opened too. Email was 76 percent of what was opened, web pages 14 percent and files 10 percent.

### Re-finding on the web too

Re-finding is not confined to personal collections. Teevan, Adar, Jones and Potts (2007) analyzed a year of Yahoo search logs, August 2004 to July 2005, from 114 users, 13,060 queries in all (§3). They counted a query as re-finding when it led to a click on a result the same user had clicked in another session. By that measure "as many as 40%" of queries were re-finding queries (abstract; 39 percent in Table 1). A third of all queries exactly repeated one the same user had issued before, against 7 percent issued by more than one user (§4).

Re-finding turns a strength of web ranking into a cost. Engines keep improving their rankings, so a result clicked last month may sit at a different rank today. Take the queries that led to a result the user had clicked before. Of their clicks, 88 percent were repeat clicks when no rank had changed, and 53 percent when one had (§6.1). Re-finding also took longer when the result had moved (§6.2). A person re-finding uses memory of where the result was, and a better ranking that moves it erases the cue. Memory of the query itself is unreliable as well. In a separate study of 119 volunteers, the original query was misremembered 30 percent of the time, though they were asked to recall it only half an hour to an hour later (§4.3).

Re-finding is also not one task. Elsweiler and Ruthven (2007) asked 36 people to record their re-finding of email and web pages for about three weeks, and classified the 412 tasks recorded (§3, §4.1). Lookup tasks seek a piece of information inside an item, such as a date in an email; they were 42.96 percent. Known-item tasks seek one whole item, such as a receipt to claim expenses; they were 46.12 percent. Multi-item tasks gather information from several items; they were 8.98 percent. Lookups dominated email re-finding, 60 percent, and known items dominated web re-finding, 52.67 percent. Lookup tasks for information last seen over a month before were rated harder than those for recently seen information (§4.2).

### Orienteering instead of searching

People often do not jump to what they know is there. Teevan, Alvarado, Ackerman and Karger (2004) interviewed 15 computer science graduate students twice a day for five days about their latest searches of email, files and the web ("Methods"). Only 39 percent of the searches involved keyword search, though the target was usually known in advance. Of 81 searches for a specific piece of information, 34 used keyword search, 42 percent ("Search Strategies"). The authors call the common alternative **orienteering**: reaching the target in small, local steps, using what is seen at each step to choose the next. One participant, Jim, looked for a professor's office number by going to the home page of her department ("Search Strategies"). Another, Rachel, found a document in her file system through a series of small steps. She could not have described it or its location in advance: "I don't know how I could have the directory in mind without knowing its name, but I felt sure which it was" ("Introduction"). Jumping straight to the target, the behavior a "perfect" search engine tries to support, they call **teleporting**.

The authors speculate, from their interviews, about why people orienteer ("The Advantages of Orienteering"). Recalling the intermediate steps is easier than naming the target. Small steps keep a sense of where one is. Arriving by a path one understands makes a result, or its absence, believable. One participant explored a company's site and two familiar sites without finding its stock price, and concluded that the company must be private. They mark the findings as qualitative and exploratory, from a population of expert users ("Methods", "Conclusion"). Among their design suggestions is to use metadata for browsing, as in the faceted image search and browsing system of Yee, Swearingen, Li and Hearst (2003), and not only in queries ("Design Implications").

A personal search tool should therefore answer queries and also let people filter and sort by date, sender, type and location, the cues that orienteering and SIS's users relied on.

### Building and evaluating a personal index

A personal index raises its own engineering problems:

- **Privacy.** Of five desktop search tools Büttcher and Clarke examined, all but Apple's Spotlight kept a separate index for each user (2005, §1; see also Bailey et al., 2006, §2.1). Built with that user's privileges, such an index cannot reveal anything the user could not already open. The privacy holds by construction, and costs an index per user. A shared machine with one system-wide index faces the access-control problem of enterprise search.
- **Formats.** SIS needed a gatherer for each source (files, web, mail) and a filter for each file format before any text could be indexed (Dumais et al., 2003, "System Architecture").
- **Evidence.** Each collection has one user, so no crowd's behavior describes any item, but that user's own history does: recently opened items are likely targets, with the long tail SIS measured.
- **Evaluation.** Elsweiler and Ruthven (2007, §1) note that many personal information management systems have been designed and "very few have been evaluated". Every collection is unique to its owner, it holds information people would rather not share, and little is known about the tasks that lead people to re-find. A shared test collection would allow algorithms to be compared, yet it could not carry each user's own memories of their own items (§2). Their diary-based method builds tasks for each participant from what that participant recorded (§5).

## Product search: records, constraints and a purchase

Product search has plenty of behavioral evidence, and its documents are only partly text.

### Documents are records

In product search the collection is a catalog. Each item is a record that mixes images, text such as titles, descriptions and reviews, and structured data such as price, brand and ratings (Tsagkias et al., 2020, §2.3). Queries are short and often name attributes instead of describing a topic. `samsung phone blue` asks for products whose brand is Samsung, whose type is phone and whose color is blue. Product search therefore combines the two traditions of [[what-is-information-retrieval|What Information Retrieval Is]]: exact filtering on attributes, as a database would do, and ranked matching over text. The ranked half treats each record as a document with several text fields, the way [[entity-oriented-search|Entity-Oriented Search]] turns knowledge-base entries into fielded documents and ranks them with BM25F.

Ranking by words alone goes wrong in a specific way. Tsagkias and colleagues (2020, §3.1.2) describe how the query `striped t-shirts` can rank striped products that are not t-shirts highly. For reasons specific to the collection, *striped* has a substantially higher idf than *t-shirts*. The word that matters most to the shopper names the product type, and the type is a constraint, not a weight. **Query understanding** therefore converts query words into attribute constraints. Tsagkias and colleagues give the example of a "query intent engine" that turns `red sneakers` into fielded queries such as `color:red` and `category:shoes` (§3.1.1). The engine must recognize three kinds of reading in queries like these:

- that `blue` is a color attribute and not a word to be matched in descriptions;
- that `iphone 15 case` asks for a case and not a phone;
- that `running shoes size 10` specifies a size to filter on.

Sorokina and Cantú-Paz (2016, §3), in a two-page talk abstract that reports no measurements, describe how Amazon Search handled the second reading. Each query is treated as a noun phrase whose head is the core product type and whose other words are modifiers. A grammar learned mostly without supervision separates *dress* in `casual dress`, a product type, from *dress* in `dress shoes`, a modifier. The detected types then exclude non-dress products and become features for ranking.

Beyond attributes, the engine must recognize what kind of shopping a query represents. Tsagkias and colleagues (2020, §2.1) report that Sondhi and colleagues (2018), at Walmart, proposed five intents: shallow exploration, targeted purchase, major-item shopping, minor-item shopping and hard-choice shopping. Home-improvement stores add a project intent that not every store has. Tsagkias and colleagues conclude that no single taxonomy of shopping intent fits every store, because it depends on the business, its inventory and its services.

### Faceted navigation

**Faceted navigation** lets the shopper add constraints after the query. The interface shows counts for the values of each attribute, such as brands, price ranges, sizes and ratings, and the shopper narrows the results by selecting values. Hearst (2006) contrasts facets with clustering. Clusters are fully automatic and can surface unexpected themes, but they are unpredictable and hard to label. The clusters Clusty.com returned for `chicken recipes` included Crockpot and Barbeque/Grilled but not Baked or Fried (p. 60). Facets are category hierarchies designed in advance, one per attribute. In her group's usability studies, faceted interfaces were "overwhelmingly preferred" for browsing tasks over a keyword search with a list of results. Participants found them easy to understand, flexible and "less likely to result in dead ends" (p. 61). Navigating the facets, she notes, "naturally builds up a complex query that is a conjunction of disjunctions over subhierarchies" (p. 61). On this page's reading, values chosen within one facet are joined by OR, and the facets are joined by AND. The concept blocks of a systematic review search in [[search-in-professional-domains|Search in Professional Domains]] have the same form, OR within a block and AND across blocks. Hearst also notes that facets require the categories to be known in advance, and that in most cases the hierarchies are built by hand (p. 61).

The counts shown beside each value let the shopper preview where each click leads. What a facet should count is less obvious than it looks, and a small catalog shows why counting over the current results, the obvious choice, is wrong.

### A worked example: facets on a twelve-item catalog

A store sells the twelve items below, an invented catalog. Each record has a title, a brand, a price, an average rating, and the sizes in stock.

| Item | Title | Brand | Price (USD) | Rating | Sizes |
|---|---|---|---|---|---|
| P1 | Brooks Ghost 15 running shoe | Brooks | 140 | 4.6 | 9, 10, 11 |
| P2 | Brooks Adrenaline GTS running shoe | Brooks | 140 | 4.5 | 10, 11 |
| P3 | Brooks trail running shoe Cascadia | Brooks | 130 | 4.2 | 9 |
| P4 | Asics Gel-Kayano running shoe | Asics | 160 | 4.7 | 9, 10 |
| P5 | Asics Novablast running shoe | Asics | 140 | 4.4 | 11 |
| P6 | Asics running socks, 3 pack | Asics | 20 | 4.3 | 9, 10, 11 |
| P7 | Saucony Ride running shoe | Saucony | 140 | 4.5 | 10 |
| P8 | Saucony Kinvara lightweight running shoe | Saucony | 120 | 4.1 | 9, 10, 11 |
| P9 | Saucony Peregrine trail shoe | Saucony | 135 | 4.4 | 10, 11 |
| P10 | Nike Pegasus running shoe | Nike | 130 | 4.3 | 9, 10, 11 |
| P11 | Nike Vaporfly racing shoe for running | Nike | 250 | 4.6 | 10 |
| P12 | Nike basketball shoe | Nike | 120 | 4.4 | 10, 11 |

**Text matching.** The query is `running shoes`. A plural *s* is removed so that *shoes* matches *shoe*, and both words are required. Nine items match: everything except the socks P6 (no *shoe*), the trail shoe P9 (no *running*), and the basketball shoe P12. Matching on *running* alone would have returned the socks. That is the problem of query understanding in miniature: the query names a product type, and the type is *shoe*. Requiring both words happens to give the right set here. A query whose type word was optional would need the type recognized as a constraint.

**Counting facet values.** Over the nine matches, the facet counts are:

| Facet | Values (count) |
|---|---|
| Brand | Asics (2), Brooks (3), Nike (2), Saucony (2) |
| Size in stock | 9 (5), 10 (7), 11 (5) |
| Price (USD) | under 125 (1), 125 to 149 (6), 150 and up (2) |
| Rating | 4.5 and up (5) |

The size counts add to 17, not 9, because size is **multi-valued**: P1 is in stock in three sizes and is counted under each. Brand and price are single-valued, so their counts add to 9.

**Selecting values.** Following the reading of Hearst's form given above, selections within a facet are combined with OR and facets with AND. Ticking Brooks and Saucony means "Brooks or Saucony", and adding size 10 means "and in stock in size 10".

**Example (the count next to an unticked brand).** The shopper ticks Brooks, and three results remain. The brand facet should now show 2 next to Saucony, not 0. If the counts were taken over the current results, every other brand would show 0, since the three results are all Brooks. The interface would then no longer tell the shopper that adding Saucony would bring in two more shoes. The remedy is to compute each facet's counts with every selection applied except that facet's own. Ticking Brooks, then Saucony, then size 10:

| Selection | Results | Brand counts | Size counts |
|---|---|---|---|
| none | 9 | Asics 2, Brooks 3, Nike 2, Saucony 2 | 9: 5, 10: 7, 11: 5 |
| Brooks | 3 (P1, P2, P3) | Asics 2, Brooks 3, Nike 2, Saucony 2 | 9: 2, 10: 2, 11: 2 |
| Brooks or Saucony | 5 (P1, P2, P3, P7, P8) | unchanged | 9: 3, 10: 4, 11: 3 |
| Brooks or Saucony, size 10 | 4 (P1, P2, P7, P8) | Asics 1, Brooks 2, Nike 2, Saucony 2 | 9: 3, 10: 4, 11: 3 |

In the last row the brand counts ignore the brand selection but apply the size filter. They answer "how many size-10 running shoes does each brand have", and Asics drops to 1 because only P4 comes in size 10. The size counts ignore the size selection but apply the brand filter.

Each count is the number of results the shopper would get if that value were the only one ticked in its facet, with the other facets' selections kept. Asics (1) means one size-10 running shoe from Asics, P4. That is what makes the counts useful for deciding where to click next. It is also why they lead to no dead ends: a value with a nonzero count cannot empty the results. Computed directly, the counts cost one pass over the matches for each facet. On this page's reasoning, the index must therefore store each document's attribute values in a form that can be read quickly for counting, kept beside the inverted index like the document data store of [[search-engine-architecture|The Architecture of a Search Engine]].

{{demo: facet-explorer | The twelve-item catalog with live facet counts. Type a query, tick facet values, and switch the counting rule. Notice that counted over the current results only, every unticked brand drops to zero, which is why each facet's counts ignore that facet's own selection.}}

### Ranking toward a purchase

Facets narrow the set. At Amazon, behavioral evidence largely decides the order within it, and the store wants that order to lead to purchases. Sorokina and Cantú-Paz (2016) describe Amazon Search's ranking. Gradient-boosted trees are trained with labels from customers' actions, such as purchases, additions to the basket and clicks (§1). One model usually covers one product category in one marketplace, "e.g., Books in Japan" (§1). The features measure properties of the product (sales, reviews), of the query and its context, and textual similarity (§2). Behavioral features "drive the rankings in Amazon Search to a much larger extent than they do in Web Search". The reason they give: hundreds of products can share nearly the same description and look equally relevant to a query, while some are far more popular (§2).

Ranking from behavior has hazards of its own:

- **Position bias.** Shoppers click results near the top more often, whatever they are. Sorokina and Cantú-Paz found that the observed click rate at a position mixes that bias with the typical relevance of results placed there. The problem is more pronounced in product search, where more products are relevant to each query and more clicks happen high on the page. They correct for it with a scheme that adapts from day to day (§2). [[learning-from-clicks|Learning from Clicks]] derives the general correction.
- **Signals that disagree.** A purchase is stronger evidence than a click and much rarer, and the two can point in opposite directions: "people click on expensive products but purchase affordable ones" (Tsagkias et al., 2020, §3.1.2). In Amazon Fashion, optimizing for any single target, whether click, add-to-cart or purchase, "does not achieve the desired outcome" (Sorokina and Cantú-Paz, 2016, §5). Customers buy discounted items and click on high-end ones. A target fusing purchases with clicks often served them better.
- **New products.** A product with no history has no behavioral features. Good priors and business rules are needed for this cold start (Tsagkias et al., 2020, §3.1.2).
- **Competing objectives.** Customers want the best quality at the cheapest price, and the business wants to maximize profit (Tsagkias et al., 2020, §2). The ranking also serves the store's image. The ring most often bought for `diamond ring` may be a cheap zirconium ring, and showing it first would make the search look "broken" (Sorokina and Cantú-Paz, 2016, §5). Amazon's remedy was to amplify, in the training set, the influence of customers who had bought or added to the cart fashion brand products.

Product search also has permissions of a kind. Regulatory and business constraints govern which products may be shown to which customers. Hunting knives cannot be sold to customers in the United Kingdom, and some products only adults may view or buy. Showing products a customer cannot buy is frustrating, and sometimes even viewing them is prohibited (Tsagkias et al., 2020, §2.2). Like an access check, the rule decides what may appear, and the ranking orders what remains.

### When nothing matches

A query that matches nothing in the catalog leaves the shopper with an empty page. Tsagkias and colleagues (2020, §2.2) note that backfilling results with related recommendations, labeled as such, is especially useful when a query has only a few results. Understanding what customers search for and do not find also shows a store the gaps in its inventory. Another response is to relax the query: drop or widen some of its constraints until something matches. [[what-is-information-retrieval|What Information Retrieval Is]] reports Lewis and Spärck Jones's suggestion that retrieval techniques could relax a database query automatically when the exact one returns nothing. Which constraints to relax is itself a ranking problem. A customer searching for `red leather jacket size m` may accept a different shade of red, but probably not a different size.

An invented six-item catalog of outerwear makes the choice concrete. The query asks for four constraints: type jacket, material leather, color red, size M.

| Item | Type | Material | Color | Size |
|---|---|---|---|---|
| J1 | jacket | leather | burgundy | M |
| J2 | jacket | leather | red | L |
| J3 | jacket | leather | black | M |
| J4 | jacket | suede | red | M |
| J5 | jacket | denim | red | M |
| J6 | coat | leather | red | M |

No item satisfies all four. Each single relaxation returns something different:

| Relaxation | Results | What the customer gets |
|---|---|---|
| Widen red to similar shades | J1 | The right jacket in burgundy |
| Drop the color | J1, J3 | Includes a black jacket |
| Drop the material | J4, J5 | Red jackets in suede and denim |
| Drop the type | J6 | A red leather coat |
| Drop the size | J2 | A jacket that does not fit |

A tempting rule is to relax whichever constraint brings back a result. Every relaxation here returns a result, so "return something" does not decide among them. The order of preference encodes knowledge about the domain, and on this page's reading of the example it runs as follows:

- colors have near neighbors that customers may accept;
- size is a hard requirement for clothing;
- material and type sit in between.

The constraints are not equal, and the order among them cannot be read off the query. This page suggests one source for it: which substitutes customers buy after a relaxed query. That is another place where product search depends on behavioral evidence.

## The three settings beside the web

Set beside the web, the three settings differ in the evidence they offer, in what limits what may be shown, and in what success means. The table summarizes this page's reading of the studies cited.

| | Web | Enterprise | Personal | Product |
|---|---|---|---|---|
| Collection | Open, huge, adversarial | Closed, heterogeneous, versioned | Private: one person's mail, files and pages | A structured catalog of records |
| Link evidence | Rich | Links vote weakly; anchor text names pages | Almost none | Little; sales and reviews describe products |
| Behavioral evidence | Enormous | Thin for most queries; a few frequent queries dominate | One person's history | Rich: clicks, baskets, purchases |
| Typical task | Find something useful | Find the official or current item | Re-find an item seen before | Find something to buy |
| What limits what may be shown | Little beyond spam and law | Permissions | Ownership: one person's items | The shopper's attributes; sales restrictions |
| What success means | A satisfied searcher | The right document found | The known item found | A purchase that serves customer and store |

Text matching runs in every column. Hawking's enterprise experiments used BM25 (2004, §4.3) and IBM's prototype a tf·idf function (Fagin et al., 2003, §4.3). SIS ranked with an Okapi-based function (Dumais et al., 2003, "Rank vs. Date Sort"), and textual similarity is among Amazon's features (Sorokina and Cantú-Paz, 2016, §2). Methods that depend only on the text, such as [[okapi-bm25|BM25]], need nothing a setting may lack, and so they transfer. They are rarely enough. SIS users sorted by date more often than by rank, and `striped t-shirts` shows idf weighting the wrong word. The settings also differ in what counts as success, and that difference shapes the measures used to evaluate them, as [[retrieval-evaluation|Retrieval Evaluation]] shows.

## Terms used on this page

- **Document-level security**: enforcing each document's permissions at search time; collection-level security grants or denies a whole repository.
- **Early binding**: in enterprise-search practice, applying permissions inside the query (as in query integration), so only readable documents are retrieved; the name can also be read as capturing permissions at indexing time.
- **Late binding**: retrieving without regard to permissions and checking each candidate before display until the page is full (as in postprocessing); the name can also be read as applying permissions current at display time.
- **Staleness**: how out of date the permissions used in a check may be.
- **Visibility density**: the fraction of a query's matches that a searcher may read, $a$ in this page's model.
- **Re-finding**: searching for an item seen before.
- **Orienteering**: reaching a target in small steps guided by what is seen at each step; teleporting is jumping to it directly.
- **Query understanding**: reading query words as attribute constraints and a product type.
- **Facet**: an attribute whose values the shopper selects to narrow the results; multi-valued when an item can have several values.
- **Query relaxation**: dropping or widening a query's constraints when the exact query matches nothing.
- **Position bias**: the tendency to click results near the top whatever they are.

## Worked problems

These problems are posed on this page's own examples: the late-binding model, the twelve-item catalog and the six jackets. The reference-pass block of `tools/experiments/foundations/product_search.py` recomputes every number.

**Problem 1 (how deep the ranking must go).** A searcher may read one matching document in five, $a = 0.2$. Find the mean and standard deviation of the number of candidates checked to fill a page of 10, the probability that the mean number of checks is enough, and the number of candidates the engine must retrieve so that a page can be filled 99 times in 100. Repeat the last two for the contractor with $a = 0.05$.

*Solution.* For $a = 0.2$ the mean is 50 and the standard deviation 14.1; 50 checks suffice with probability 0.556; and 89 candidates are needed for 99 percent. For the contractor, 200 checks suffice with probability 0.545, and 371 candidates are needed.

- Mean: $10/a = 10/0.2 = 50$.
- Variance: $10(1 - a)/a^2 = 10 \times 0.8/0.04 = 200$, so the standard deviation is $\sqrt{200} \approx 14.1$.
- $P(N \le 50)$ is the sum of $P(m) = \binom{m-1}{9}\,0.2^{10}\,0.8^{m - 10}$ for $m$ from 10 to 50, which the script evaluates as 0.556. The mean is enough a little more than half the time: the distribution has a long right tail, so its mean lies a little above its median.
- The smallest $m$ with $P(N \le m) \ge 0.99$ is 89. Retrieving 100 candidates gives 0.9977.
- For $a = 0.05$: the variance is $10 \times 0.95/0.0025 = 3{,}800$ and the standard deviation 61.6. $P(N \le 200) = 0.545$, and the 99th percentile is 371.

An engine that retrieves only the top 100 results before checking permissions serves the first searcher almost always. For the contractor, 100 candidates fill a page with probability 0.028, about one search in 36, and even 200 candidates suffice only 54.5 percent of the time. That is the precise sense in which the ranking must retrieve deep enough to supply the users with the narrowest permissions.

**Problem 2 (facet counts after two selections).** On the nine matches for `running shoes`, the shopper ticks the price band 125 to 149 and then the brand Nike. Give the results and all four facets' counts after each tick, under the rule that a facet's counts ignore that facet's own selection.

*Solution.* The first tick leaves six shoes (P1, P2, P3, P5, P7, P10) and the second leaves one, P10.

After ticking 125 to 149:

| Facet | Selections applied to the count | Counts |
|---|---|---|
| Brand | price | Asics 1, Brooks 3, Nike 1, Saucony 1 |
| Size | price | 9: 3, 10: 4, 11: 4 |
| Price | none | under 125: 1, 125 to 149: 6, 150 and up: 2 |
| Rating | price | 4.5 and up: 3 |

- The six shoes priced from 125 to 149 are P1, P2 and P3 (Brooks), P5 (Asics), P7 (Saucony) and P10 (Nike), which gives the brand counts. P4 at 160 and P11 at 250 are in the band above, and P8 at 120 is in the band below.
- Sizes among the six: size 9 is in stock for P1, P3 and P10; size 10 for P1, P2, P7 and P10; size 11 for P1, P2, P5 and P10.
- The price facet ignores its own selection, so it still shows all nine matches: 1, 6 and 2.
- Ratings of 4.5 and up among the six: P1 (4.6), P2 (4.5) and P7 (4.5).

After also ticking Nike:

| Facet | Selections applied to the count | Counts |
|---|---|---|
| Brand | price | Asics 1, Brooks 3, Nike 1, Saucony 1 |
| Size | price and brand | 9: 1, 10: 1, 11: 1 |
| Price | brand | 125 to 149: 1, 150 and up: 1 |
| Rating | price and brand | none |

- The brand counts do not change, because they never applied the brand selection.
- The price counts now apply the brand selection: Nike's running shoes are P10 at 130 and P11 at 250. The band under 125 disappears, because the basketball shoe P12 at 120 does not match the query.
- The single result P10 is in stock in all three sizes and is rated 4.3, so no rating value has a count.

Every count answers the same question: how many results there would be if that value were the only one ticked in its facet, with the other facets' selections kept. Ticking 150 and up in place of 125 to 149 would give exactly one result, the Vaporfly P11.

**Problem 3 (ordering the relaxations by a penalty).** Suppose the store scores each jacket by a penalty for each constraint it fails: 4 for the wrong size, 3 for the wrong type, 2 for the wrong material, 1 for a different color and 0.5 for a similar shade. The weights are illustrative. Rank the six items for `red leather jacket size m`.

*Solution.* The order is J1, J3, then J4 and J5 tied, then J6, then J2.

Each of the six items fails exactly one of the four constraints, so each has a single penalty:

| Item | Constraint failed | Penalty |
|---|---|---|
| J1 | color (burgundy, a similar shade) | 0.5 |
| J3 | color (black) | 1 |
| J4 | material (suede) | 2 |
| J5 | material (denim) | 2 |
| J6 | type (coat) | 3 |
| J2 | size (L) | 4 |

Counting failed constraints alone could not order the items, since all six fail one. The weights are where the knowledge about the domain enters: the jacket that does not fit comes last, and the near shade comes first. Changing the weights changes the order. A store that made material matter more than type would move J6 above J4 and J5. That is why this page suggests learning the order from what customers buy after a relaxed query, and why no single setting of the weights is correct for every category of product.

## Constraints decide what may be shown; evidence decides the order

The intranet's forty results for `travel policy` need not mean a poor engine: the intranet lacks evidence the web supplies, and each of the three settings answers that lack by moving work into exact constraints. Constraints are exact and decide eligibility; evidence is graded and decides order. On this page's reading, that is the division that [[what-is-information-retrieval|What Information Retrieval Is]] draws between data retrieval and information retrieval, applied inside one system, and each setting's characteristic failures come from mixing the two.

Three cases from above carry the claim. A permission says nothing about relevance, yet applied after scoring with shared statistics it lets unreadable documents shape the order and leak their content. `striped t-shirts` weights a type word as evidence when it is a constraint. A facet counted under its own selection shows zero beside brands that would add shoes. Once the constraints are settled, ranking proper works with whatever evidence the setting offers, and text matching is the one kind every setting has.

Other pages take these threads further. [[designing-a-modular-search-engine|Designing a Modular Search Engine]] shows how an engine is built so that its text analysis, index and ranking can each be replaced for the setting at hand. One setting needs a permission filter, another date sorting, a third attribute parsing and facet counting. [[federated-search|Federated Search]] establishes how to choose among repositories that cannot share one index and how to merge their answers. [[learning-to-rank|Learning to Rank]] and [[learning-from-clicks|Learning from Clicks]] derive the models behind product ranking and the correction for position bias. [[search-in-professional-domains|Search in Professional Domains]] treats the opposite searcher: a specialist for whom one missed document is costly.

## References

- Bailey, P., Hawking, D., and Matson, B. (2006). Secure search in enterprise webs: Tradeoffs in efficient implementation for document level security. In *Proceedings of CIKM 2006*, 493–502. Cited from the authors' version.
- Büttcher, S., and Clarke, C. L. A. (2005). A security model for full-text file system search in multi-user environments. In *Proceedings of the 4th USENIX Conference on File and Storage Technologies (FAST '05)*, 169–182. Read §§1, 4–6 and 9 in full; §§3, 7 and 8 in part.
- Craswell, N., de Vries, A. P., and Soboroff, I. (2005). Overview of the TREC-2005 Enterprise track. In *Proceedings of the Fourteenth Text REtrieval Conference (TREC 2005)*.
- Dumais, S., Cutrell, E., Cadiz, J. J., Jancke, G., Sarin, R., and Robbins, D. C. (2003). Stuff I've Seen: A system for personal information retrieval and re-use. In *Proceedings of SIGIR 2003*, 72–79. The paper's sections are unnumbered and are cited by their headings.
- Elsweiler, D., and Ruthven, I. (2007). Towards task-based personal information management evaluations. In *Proceedings of SIGIR 2007*, 23–30. Cited from the accepted manuscript.
- Fagin, R., Kumar, R., McCurley, K. S., Novak, J., Sivakumar, D., Tomlin, J. A., and Williamson, D. P. (2003). Searching the workplace web. In *Proceedings of WWW 2003*, 366–375.
- Hawking, D. (2004). Challenges in enterprise search. In *Proceedings of the 15th Australasian Database Conference (ADC 2004)*, 15–24.
- Hearst, M. A. (2006). Clustering versus faceted categories for information exploration. *Communications of the ACM*, 49(4), 59–61.
- Lewis, D. D., and Spärck Jones, K. (1996). Natural language processing for information retrieval. *Communications of the ACM*, 39(1), 92–101. Not read for this page; its §8 is cited as [[what-is-information-retrieval|What Information Retrieval Is]] reports it.
- ServiceNow (2026). Content security in AI Search. *ServiceNow AI Platform Administration* documentation, Brazil release (updated 13 November 2026). Read through a fetch tool, section by section, on 20 December 2026; the page renders only with JavaScript.
- Sondhi, P., Sharma, M., Kolari, P., and Zhai, C. (2018). A taxonomy of queries for e-commerce search. In *Proceedings of SIGIR 2018*, 1245–1248. Not read; its five intents are cited as Tsagkias and colleagues (2020, §2.1) report them.
- Sorokina, D., and Cantú-Paz, E. (2016). Amazon search: The joy of ranking products. In *Proceedings of SIGIR 2016*, 459–460.
- Teevan, J., Adar, E., Jones, R., and Potts, M. A. S. (2007). Information re-retrieval: Repeat queries in Yahoo's logs. In *Proceedings of SIGIR 2007*, 151–158.
- Teevan, J., Alvarado, C., Ackerman, M. S., and Karger, D. R. (2004). The perfect search engine is not enough: A study of orienteering behavior in directed search. In *Proceedings of CHI 2004*, 415–422. The paper's sections are unnumbered and are cited by their headings.
- Tsagkias, M., King, T. H., Kallumadi, S., Murdock, V., and de Rijke, M. (2020). Challenges and research opportunities in eCommerce search and recommendations. *SIGIR Forum*, 54(1), article 2, 1–23.
- Yee, K.-P., Swearingen, K., Li, K., and Hearst, M. (2003). Faceted metadata for image search and browsing. In *Proceedings of CHI 2003*, 401–408. Not read; cited as Teevan and colleagues (2004, "Design Implications") cite it.
