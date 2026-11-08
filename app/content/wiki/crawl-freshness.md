---
title: Freshness and Recrawling
summary: Keeping a crawled collection current as pages change. Measuring freshness and age, modeling page changes as a Poisson process, why revisiting pages in proportion to how often they change is worse than revisiting them uniformly, and how conditional requests, sitemaps, and notifications make recrawling cheaper.
tags: information retrieval, web crawling, freshness
topic: web-crawling
---

A crawl is a snapshot, and the web does not hold still. Pages are edited, moved, and deleted, and new ones appear. A search engine whose copy of a page is out of date may rank it for words it no longer contains, or show a snippet that no longer matches. Freshness is one of the features Manning, Raghavan, and Schütze (2008, §20.1.2) say a crawler should provide: it should run continuously and revisit each page at a rate suited to how often that page changes. Choosing those rates is a resource allocation problem, and its best solution is not the obvious one.

## How pages change

Studies that fetched the same pages repeatedly found that change is very uneven. Cho and Garcia-Molina (2000) crawled 720,000 pages from 270 popular sites every day for four months. Some pages changed every time they were visited and many did not change at all during the study, and commercial sites changed far more often than educational or government ones. Fetterly, Manasse, Najork, and Wiener (2003) followed 151 million pages weekly for eleven weeks and found that most changes were small, often limited to markup, while a minority of pages changed substantially and repeatedly.

Cho and Garcia-Molina found that the changes of an individual page were well described by a **Poisson process**: changes arrive independently at random times, at an average rate $\lambda$ that differs from page to page. Under this model, the probability that a page has not changed in the $t$ days since it was fetched is $e^{-\lambda t}$.

## Measuring freshness

Cho and Garcia-Molina (2003a) defined two measures of how current a collection is:

- **Freshness** is the fraction of the collection's pages whose copies are up to date, that is, identical to the live page.
- **Age** is how long a page's copy has been out of date, zero for a current copy, averaged over the collection.

Freshness counts how many copies are stale. Age also counts how stale they are.

If a page with change rate $\lambda$ is revisited every $I$ days, its expected freshness, averaged over time, is

$$\bar{F} = \frac{1}{I} \int_0^I e^{-\lambda t}\, dt = \frac{1 - e^{-\lambda I}}{\lambda I}.$$

Just after a visit the copy is certainly fresh, and it becomes less likely to be fresh as time passes without another visit.

## Proportional is not optimal

A crawler has a fixed budget of fetches per day. The intuitive policy is to visit each page in proportion to how often it changes, so that a page changing ten times as often is visited ten times as often. Cho and Garcia-Molina (2003a) showed that this **proportional** policy is worse for freshness than simply visiting every page equally often.

A two-page example, with the change rates Cho and Garcia-Molina use, shows why. One page changes 9 times a day on average and the other once a day, and the crawler can make 10 visits a day in total.

| Policy | Visits per day | Freshness of fast page | Freshness of slow page | Mean freshness |
|---|---|---|---|---|
| Uniform | 5 and 5 | 0.464 | 0.906 | 0.685 |
| Proportional | 9 and 1 | 0.632 | 0.632 | 0.632 |
| Best split | 6.89 and 3.11 | 0.558 | 0.855 | 0.707 |

The proportional policy spends 9 visits keeping the fast page fresh 63 percent of the time. Moving four of those visits to the slow page costs the fast page some freshness but raises the slow page from 63 to 91 percent. Each visit to a page that changes very often buys little, because its copy goes stale again almost immediately. The best allocation, found by searching splits in steps of 0.01 visits, still gives the fast page more visits than the slow one, but far fewer than in proportion to its change rate.

In general, Cho and Garcia-Molina showed that the policy that maximizes freshness visits pages with moderate change rates most, and visits pages that change extremely often *less* than slower ones, since keeping them fresh is a losing battle. A real crawler also weighs each page by its importance. A stale copy of a popular page costs more than a stale copy of an obscure one, so important pages get more visits than their change rate alone would justify.

Estimating the change rate is itself a problem, because the crawler sees a page only when it visits. If the page differs from the last visit, it has changed at least once, but the crawler cannot tell how many times. Cho and Garcia-Molina (2003b) give estimators that correct for the changes a crawler misses between visits.

## Cheaper revisits

Revisiting is less costly when the server can say that nothing has changed.

- **Conditional requests.** When a server sends a page, it may include an `ETag`, an identifier for that version of the page, and a `Last-Modified` date. On the next visit, the crawler sends them back in `If-None-Match` and `If-Modified-Since` headers. If the page has not changed, the server answers with status 304 (Not Modified) and no body (Fielding, Nottingham, and Reschke, 2022). On this site, a stylesheet fetched a second time with its validators came back as a 304 with no body instead of the 18,198 bytes it had at the time. The site's pages, which are generated by the application on each request, send no validators, so every revisit transfers the whole page.
- **Sitemaps.** A site can list its URLs in an XML sitemap, giving each one an optional last-modified date. A crawler that reads the sitemap can skip pages whose dates have not changed and discover new pages that have no links yet.
- **Notifications.** Some sites announce changes instead of waiting to be checked. RSS and Atom feeds list recent updates, and protocols such as IndexNow let a site notify participating search engines when a URL changes.

Each of these depends on the site's cooperation and honesty. A server that sends a fresh `Last-Modified` date on every request, or none, gives the crawler no help, and the crawler must fetch the page and compare the content itself, as [[monitoring-websites|monitoring websites]] does.

## References

- Cho, J., and Garcia-Molina, H. (2000). The evolution of the web and implications for an incremental crawler. In *Proceedings of VLDB 2000*, 200–209.
- Cho, J., and Garcia-Molina, H. (2003a). Effective page refresh policies for web crawlers. *ACM Transactions on Database Systems*, 28(4), 390–426.
- Cho, J., and Garcia-Molina, H. (2003b). Estimating frequency of change. *ACM Transactions on Internet Technology*, 3(3), 256–290.
- Fetterly, D., Manasse, M., Najork, M., and Wiener, J. L. (2003). A large-scale study of the evolution of web pages. In *Proceedings of WWW 2003*, 669–678.
- Fielding, R., Nottingham, M., and Reschke, J. (2022). *HTTP Semantics*. RFC 9110, Internet Engineering Task Force.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 20.1. Cambridge University Press.
