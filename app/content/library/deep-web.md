---
title: The Deep Web
summary: The part of the web a link-following crawler cannot reach, which is private sites, results behind search forms and content built by scripts. What Bergman's estimate of 400 to 550 times the surface web (March 2000) and a 2004 survey of 307,000 sites measured, and how such sizes are estimated by capture and recapture, with the reason the estimates count low. The routes in are surfacing forms with query templates, the informativeness test and ISIT (worked on a used-car form and run on a synthetic one), rendering scripts in a headless browser, and sitemaps. Worked problems on index sizes, templates and sitemap limits.
tags: information retrieval, web crawling, deep web
parent: web-crawling
---

A link-following crawler misses private sites, pages behind search forms and content built by scripts. Bergman (2001) put the deep web at 400 times the surface web by bytes and 550 times by documents in March 2000, totals computed for 100,000 sites, though he judged his overlap estimates of 43,761 to 96,702 sites too low and the count nearer 200,000; a 2004 survey estimated 307,000 sites. Overlap (capture-recapture) estimates assume independent samples, and samples favoring the same pages make them count low. Google surfaced forms by keeping query templates whose distinct result pages numbered at least a quarter of their submissions (Madhavan and colleagues, 2008); crawlers also render scripts and read sitemaps. Limits: the size figures date from 2000 and 2004, and surfacing samples a database rather than exhausting it.

An earlier crawl of this site, reported on 7 November 2026, when the site had 77 wiki articles, found every article and missed one page. The site then had a wiki index at `/wiki/` that no other page linked to, and a crawler that learns of pages only through links had no way to know it existed. The same blindness, at scale, hides whole databases. One search form on cars.com had five inputs whose values could be combined in more than 240 million ways, while the site listed about 650,000 cars for sale (Madhavan and colleagues, 2008, §1, citing the site). No link leads to any one of those result pages, and submitting every combination would fetch mostly empty or repeated ones. Pages like these, which no link reaches, make up the deep web.

Content that cannot be reached by following links from pages a crawler already knows is the **deep web**, also called the hidden or invisible web; what a crawler can reach is the surface web. Sources draw the line in slightly different places. Croft, Metzler and Strohman (2010, §3.2.5) count private sites, form results and scripted pages. Madhavan and colleagues (2008, §1) mean content behind HTML forms. Raghavan and Garcia-Molina (2001, §1) describe the complement, the "publicly indexable Web", as the pages reachable by following links, leaving out search forms and pages that need a login or prior registration. The line matters because a page that no crawler reaches and no link names is missing from every search engine's results, however well it would answer a query.

This page assumes the crawl loop and the shape of the web graph from [[what-a-web-crawler-does|What a Web Crawler Does]], and the fetch-and-parse modules of [[crawler-architecture|Crawler Architecture]]. It is the home of the three kinds of deep web content, the published estimates of its size, capture-recapture estimation of index and web sizes, the surfacing of forms with query templates and the informativeness test, script rendering for crawlers, and the Sitemaps protocol. It follows Croft, Metzler and Strohman (2010, §§3.2.5–3.2.6), Manning, Raghavan and Schütze (2008, §19.5) and Madhavan and colleagues (2008, §§1–5).

## What a link-following crawler cannot reach

Croft, Metzler and Strohman (2010, §3.2.5, pp. 41–43) sort the content that a crawler has difficulty finding into three kinds: private sites, form results and scripted pages. Each hides content from a crawler for a different reason, and each calls for a different response.

### Private sites

Some content is private by design. Email, bank accounts and company intranets require a login, and Croft, Metzler and Strohman note that such sites may have no incoming links and generally want to block crawlers (§3.2.5). A general web crawler has no credentials and should not seek any. Madhavan and colleagues (2008, §2) exclude every form with a password input or with words typically associated with personal information, such as "username" and "login". Search over private content is offered instead by the systems that hold it, as [[enterprise-personal-and-product-search|Enterprise, Personal, and Product Search]] and [[search-applications|Search Applications]] describe. Most of the deep web is not private in this sense, by Bergman's estimate: "A full ninety-five per cent of the deep Web is publicly accessible information -- not subject to fees or subscriptions" (Bergman, 2001, Summary).

### Form results

Much public information is reached only through a form. A flight search, a library catalog, a patent database or a government registry generates its result pages from a database, in response to the values a user enters. Croft, Metzler and Strohman's example is an airline site that shows timetables only after a trip has been entered (§3.2.5). There may be no link to any single result, and a text box accepts any string, so the possible queries are without number. A crawler that only follows links sees the form and nothing behind it.

### Scripted pages

Many sites send a nearly empty HTML page and build the visible content in the browser with JavaScript, fetching data from the server as the page runs. A crawler that downloads and parses the HTML, as [[crawler-architecture|Crawler Architecture]] describes, sees only the shell and the script tags. A link that a script creates is not in the HTML the crawler receives, so the crawler must run the script to find it (Croft, Metzler and Strohman, 2010, §3.2.5, who name Flash, a browser plug-in, beside JavaScript).

A flight-status page built this way might send only this much HTML:

```html
<div id="flights">Loading...</div>
<script src="/static/status.js"></script>
```

In a browser, `status.js` runs and requests `/api/departures?airport=RDU`. It receives a list of flights as JSON and writes a table of them into the `flights` element.

**Example (what a crawler without scripts sees).** A crawler that parses HTML but runs no scripts indexes from the flight-status page a document whose entire text is "Loading...", with no links to the individual flights. The JSON request, by contrast, has a URL of its own and returns the data in a form a program can read directly, which is why, for a program that needs only the data, it is often the better target.

**Example (dynamic is not the same as hidden).** A common reading equates the deep web with dynamically generated pages. Croft, Metzler and Strohman (2010, §3.2.5, p. 42) reject it. Many sites generate every page on the server and are easy to crawl, wikis among them, while some static files can be reached only through a form and cannot be crawled at all. What hides a page from a crawler is the missing link, or a link missing from the HTML the crawler receives, not the way the page was made.

## How large the deep web was estimated to be

The deep web has been estimated, never counted, and the best-known estimates describe the web of 2000 and 2004. Croft, Metzler and Strohman (2010, §3.2.5, pp. 41–42) put the state of knowledge this way: "Some studies have estimated that the deep Web is over a hundred times larger than the traditionally indexed Web, although it is very difficult to measure this accurately."

**Bergman (2001).** A study by BrightPlanet, a company whose software queried deep web databases, used data collected between 13 and 30 March 2000. Its key findings put the deep web at 7,500 terabytes against 19 terabytes for the surface web, and at nearly 550 billion documents against one billion, held by more than 200,000 deep web sites (Summary). The two ratios, about 400 times by bytes and 550 times by documents, are the paper's headline: the deep web is "400 to 550 times larger than the commonly defined World Wide Web" (Summary). Bergman's documents on the deep web are database records, so the second ratio compares records behind search forms with pages in search engines' indexes.

The estimate was built in three steps (sections "Deep Web Site Qualification" to "Deep Web Size Analysis"). A pool of about 17,000 search sites was assembled from existing directories of searchable databases and filtered. The number of deep web sites was estimated by overlap analysis, the method of the next section. Then 100 sites drawn at random from the pool were characterized, giving a mean of 5.43 million records per site, and the per-site means were multiplied by the number of sites. The median site held only 4,950 records (section "General Deep Web Characteristics"), so the mean, and with it the totals, rests on a few very large databases; the sixty largest sites alone held about 750 terabytes (Summary). Three details change how the totals read.

- The site count is a judgment above the measurements. Overlap among three directories of searchable databases, the approach the paper calls most relevant, gave 43,761 to 96,702 sites (Table 5), and the mean across all its methods was about 76,000. The paper argues that these count low, for the reason derived under "Why overlap estimates count low" below, and concludes that the number is "on the order of 200,000".
- The totals correspond to 100,000 sites, though the text says it multiplies by 200,000. The paper's note 39 says that the site count was updated from the first version (26 July 2000), which used 100,000, "but overall deep Web size estimates have not", and note 44 says that 200,000 sites would double the storage to about fifteen petabytes; the ratios are kept on the argument that the surface web had also doubled, to about 2 billion documents. The arithmetic agrees: 5.43 million records times 100,000 sites is 543 billion (this site's arithmetic).
- The per-site size is printed as 74.4 MB, but 5.43 million records at the paper's mean of 13.7 KB come to about 74.4 GB, the figure that 7,440 terabytes over 100,000 sites requires (this site's arithmetic).

The paper also gives the spread: at the lowest and highest of its site estimates, the deep web is 120 to 620 times the surface web by bytes and 170 to 840 times by documents (section "Deep Web is 500 Times Larger than the Surface Web").

**Chang, He and Zhang (2005).** A survey of April 2004, which sampled web servers among 1,000,000 randomly generated IP addresses, estimated 307,000 deep web sites offering 450,000 databases through 1,258,000 query interfaces (§1). The authors compare it with Bergman's estimate of 43,000 to 96,000 sites, "a 3-7 times increase in 4 years" (§1). The two counts come from different methods, one from the overlap of directories and the other from a sample of the address space, so the increase mixes growth with the change of method (this site's reading). Against the count of about 200,000 that Bergman himself preferred, 307,000 is about 1.5 times as many (this site's arithmetic). The same survey found query interfaces close to a site's root page: none more than 5 links deep, and 94% within 3 (§3.2). Croft, Metzler and Strohman (2010, chapter 3, References and Further Reading, p. 69) cite He, Patel, Zhang and Chang (2007) for a more recent survey showing that the deep web "has continued to expand rapidly".

This page cites no census later than 2004. On this page's reading, the figures support a deep web some two orders of magnitude larger than the indexed web of 2000, by the measures Bergman chose (120 to 840 times across his estimates), and a count of deep web sites in the hundreds of thousands by 2004.

## Estimating a size that cannot be counted

Both Bergman's site count and the classic estimates of search-engine size rest on one method: compare two samples and count what they share. Bergman's illustration makes the idea concrete. Suppose a population holds 100 sites and two directories each list 50 of them, independently. About 25 sites should then appear in both. Then 25 of the second directory's 50 listings are in the first, so the first covers about half the population, and the population is 50/(25/50) = 100 (section "Estimation of Total Number of Sites"). With real directories, Lycos listed 5,081 deep web sites and Infomine 2,969, and 156 appeared in both, so the population estimate is $5{,}081 \times 2{,}969 / 156 \approx 96{,}702$ (Table 5).

The method is the **capture-recapture method**, which Manning, Raghavan and Schütze (2008, §19.5) apply to the indexes of two search engines. Bharat and Broder (1998), who describe their work as "the first attempt to measure the coverage and overlap of public Web search engines using a statistically sound sampling technique" (§6), applied it to four engines in 1997 through their public query interfaces.

Two engines each hold part of the web. If the share of one engine's pages that the other also holds is known from both sides, the shares give the ratio of the two indexes. Bharat and Broder's own illustration: sets of 4 and 12 pages share 2, so half of a sample from the first lies in the second, a sixth of a sample from the second lies in the first, and the second is $(1/2)/(1/6) = 3$ times the first (§2.1).

**The formal version.** Let engines $E_1$ and $E_2$ index $\lvert E_1 \rvert$ and $\lvert E_2 \rvert$ pages. Sample pages at random from $E_1$ and test whether each is in $E_2$, and let $x$ be the fraction that is. Do the same from $E_2$ into $E_1$, with fraction $y$. Both experiments estimate the size of the same set, the pages the two engines have in common:

$$x\,\lvert E_1 \rvert \approx \lvert E_1 \cap E_2 \rvert \approx y\,\lvert E_2 \rvert, \qquad \text{so} \qquad \frac{\lvert E_1 \rvert}{\lvert E_2 \rvert} \approx \frac{y}{x}.$$

In words, the larger index is the one whose sample the other engine misses more often. This much needs only that the samples are fair. One more assumption gives the size of the whole. If $E_1$ is a random subset of a web of $W$ pages, chosen independently of $E_2$, then a page of $E_2$ is in $E_1$ with probability $\lvert E_1 \rvert / W$. So $y \approx \lvert E_1 \rvert / W$, and

$$W \approx \frac{\lvert E_1 \rvert}{y} = \frac{\lvert E_1 \rvert\,\lvert E_2 \rvert}{\lvert E_1 \cap E_2 \rvert},$$

which is Bergman's formula for the number of deep web sites, with directories in place of engines.

A check by simulation: on a made-up web of 1,000,000 pages, one engine indexes 300,000 at random and the other 180,000, and 1,000 pages are sampled from each. Over 30 seeded runs the median estimate of the ratio is 1.665 (middle half of the runs 1.541 to 1.744) against a true $300{,}000/180{,}000 = 1.667$. The median estimate of $W$ is 1,003,356 (963,872 to 1,055,411). The script `tools/experiments/crawling/deepweb_examples.py` runs the simulation and asserts these numbers.

Bharat and Broder used the second formula in November 1997. AltaVista reported about 100 million pages and appeared to hold about half of each other engine's index, so "the static portion of the Web could be estimated to be at least 200 million pages" (§5), a figure they call a conjecture (§6).

### Why overlap estimates count low

The assumption of independence is the weak point, and Manning, Raghavan and Schütze (2008, §19.5) say that it is "far from true" for engines built by crawling. Suppose instead that both engines favor the same pages, as crawlers do when they reach well-linked pages first ([[what-a-web-crawler-does|What a Web Crawler Does]]). Then a page of $E_2$ is in $E_1$ with probability greater than $\lvert E_1 \rvert / W$, the fraction $y$ comes out too large, and $\lvert E_1 \rvert / y$ comes out too small. Both historical estimates reason this way. Bharat and Broder note that "all engines have a bias towards well-connected, content-rich pages", so the true size was "probably larger" than 200 million (§5). Bergman notes that directories choose their listings on purpose and that engines list databases more often because more pages link to them, so his overlap analysis "represents a lower bound" (section "Estimation of Total Number of Sites"). The same correlation explains why Bharat and Broder sample each engine from itself: if one engine served as the source of samples for two others, the engine more correlated with it "will unfairly appear to be bigger" (§2.2).

Drawing a fair sample is the second difficulty. Without access to an engine's index, the usual method poses a random query, takes a random page from the top 100 results, and tests whether the other engine holds that page with a conjunctive query of 6 to 8 of its rarest words (Manning, Raghavan and Schütze, 2008, §19.5; Bharat and Broder, 1998, §3, use the $k$, "say 8", most significant terms). Each step adds a bias: toward long documents, toward the first engine's ranking, and from how the second engine handles a long conjunctive query. The web itself has no finite size, since servers generate pages without limit. Manning, Raghavan and Schütze call what the method yields "crude estimates of the ratio of the index sizes" (§19.5); an estimate of the size of the whole web is weaker still, and on the argument above, a floor.

## Routes into the deep web

Each route into the deep web replaces the link that is missing with another source of URLs: a generated form submission, a script run as a browser would run it, or a list the site publishes.

### Surfacing form results

A crawler can try to fill in forms itself. Raghavan and Garcia-Molina (2001) built HiWE, a task-specific crawler that matched the labels of a form's fields against a table of labels and candidate values, filled from values a person supplies for the task, built-in categories such as dates, outside sources and the menus of forms seen during the crawl (§§2.1, 3.2 and 3.4). Google's approach, described by Madhavan and colleagues (2008), was to **surface** form results: to compute submissions for each form in advance and add the result pages to the ordinary index.

1. For each form, choose combinations of inputs that produce distinct, informative result pages.
2. Generate the URLs of those result pages.
3. Add them to the ordinary crawl.

The approach works only for forms submitted with GET, whose parameters appear in the URL, so each result page has a URL of its own; a POST form's results all share the action's URL and cannot be indexed one by one (§2). Menus are filled with their listed values. A search box is filled by probing: seed words are the form page's words of highest [[tf-idf|TF-IDF]] weight, and further keywords are chosen the same way from the result pages the probes return (§5.1). The result pages then become ordinary documents, reachable by any query. Madhavan and colleagues report that their analysis found on the order of 10 million high-quality HTML forms, that the system had surfaced several million forms in 45 languages, and that surfaced pages appeared among the first 10 results on Google.com for more than 1,000 queries per second (§1). Their aim was good but possibly incomplete coverage of many sites rather than complete coverage of a few, relying on the ordinary crawler to follow links from the surfaced pages (§3.2).

#### Why forms cannot simply be enumerated

Consider a used-car search form with three menus, make (40 options), body style (8) and year (20), and a text box for a zip code. With the text box left empty, the menus alone give $40 \times 8 \times 20 = 6{,}400$ combinations. At a polite rate of one request every 10 seconds, submitting them all takes 17.8 hours, for one form on one site. The text box multiplies that by every zip code. Many of the combinations return nothing, and many return the same cars sorted differently or split across pages. The cars.com form that Madhavan and colleagues cite shows the same gap at full size: more than 240 million combinations for about 650,000 cars (§1). The script `deepweb_examples.py` computes the used-car numbers.

Madhavan and colleagues (2008, §3.1) describe the choice in terms of **query templates**. A template names the inputs that will be varied, its *binding* inputs, and leaves the rest at their defaults: the empty string for a text box, and for a menu its default value, in the hope that it means "any" (§3.1). The number of binding inputs is the template's *dimension*. The template {make} generates 40 submissions, and the template {make, year} generates 800, which take 2.2 hours at the same rate. Instead of submitting every combination, the crawler searches for templates whose results are worth indexing.

#### The informativeness test

A template is judged by an **informativeness test**: it is worth keeping if different inputs bring back different pages. The crawler submits the template's queries, computes a signature of each result page's content, and counts the distinct signatures. If the result pages are mostly distinct, the template is *informative*; if many share a signature, it is not. Formally, with $G$ the set of submissions a template generates and $S$ the set of distinct signatures of their result pages, the template is informative if $\lvert S \rvert / \lvert G \rvert \ge \tau$. Madhavan and colleagues define the test in §4.1 and call the ratio the distinctness fraction.

Few distinct pages, they argue, point to one of three causes (§4.1): a binding input that only changes the presentation, such as the sort order, so that many submissions return the same records; a dimension too high for the database, so that many submissions return the same empty page; or an error that returns the same error page. The signature must therefore ignore HTML formatting, the order of results, small differences such as advertisements, and the submitted values themselves, which a "no results for ..." page repeats. It does the work of the fingerprints in [[near-duplicate-detection|Near-Duplicate Detection]].

The threshold comes from the data (§4.4). Among templates of dimension 1, about 10% had a distinctness fraction of 0 (every submission an HTTP error) and about 15% a fraction of 1, and the distribution fell steeply below 0.2. Since only menus with at least 5 values were considered, a menu whose every value returns the same page has a fraction of at most $1/5$; any threshold above 0.2 separates such menus. They used $\tau = 0.25$, together with a second threshold of 0.2 on signatures not already produced by another template of the same form (§§4.3 and 4.4).

Suppose, for illustration, the following counts for the used-car form:

| Template | Submissions $\lvert G \rvert$ | Distinct pages $\lvert S \rvert$ | Ratio | Verdict |
|---|---|---|---|---|
| {make} | 40 | 37 | 0.925 | informative |
| {style} | 8 | 1 | 0.125 | uninformative |
| {make, style} | 320 | 251 | 0.784 | informative |

The template {style} is uninformative because, in this hypothetical form, the default make returns no records at all. Every body style gives the same "no results" page. This is the kind of form Madhavan and colleagues describe (§4.2), with one primary input and others that only refine it.

**Example (the template {year}).** The template {year}, with its 20 submissions, is uninformative for the same reason as {style}. With make at its default, every year returns the same "no results" page: one signature in 20 submissions, a ratio of 0.05.

#### Searching the templates: ISIT

Their algorithm, ISIT (Incremental Search for Informative Query Templates), exploits forms of this kind (§4.2). It starts from templates of dimension 1 and extends each informative one by one more input at a time, so {style} and {year} are never extended on their own. A form with 6 inputs has $2^6 - 1 = 63$ possible templates, 41 of them of dimension 3 or less. In their experiments, on a sample of 500,000 forms for which at least one informative template was found, with select menus of at least 5 values as candidate inputs, ISIT tested 17.43 templates per 6-input form on average and found 7.17 informative (§4.4, Table 3). They also limited templates to dimension 3 and to at most 10,000 generated URLs each, and tested a template with many submissions on a sample of 200 (§4.3). The result pages of the informative templates, with duplicate signatures removed, are what enters the index (§4.2). Problem 3 below runs the whole algorithm on a synthetic form, with counts computed by script in place of the illustrative ones above.

The bottom-up search has a failure the authors name: a form that needs two inputs together, such as make and zip code, has no informative template of dimension 1, so ISIT never reaches the pair; they suggest testing templates of dimension 2 when no template of dimension 1 passes (§4.2).

How far the method reaches was measured on two sets of forms (§4.4). On 12 sites whose number of records could be found, ISIT generated far fewer URLs than the Cartesian product and retrieved more than half of the records on all but one, the exception a database of more than 100,000 records (Table 4). On all forms in Google's index with at least one menu of 5 or more values and no text box, it found an informative template for 48%. Among the failures with a single menu, 18% returned only HTTP errors and 54% returned byte-for-byte identical pages, and the authors found on inspection that JavaScript was the predominant reason: those forms ignored the GET URL and ran entirely in script. Leaving out the forms affected by JavaScript and those that could not be crawled, they generated URLs for 80% of forms with one menu.

Surfacing also raises questions of politeness. Crawling too many URLs, Madhavan and colleagues write, would pose "an unreasonable load on web servers hosting the HTML forms" (§1), and their test fetches were spread over about a week per form site (§4.4). Every generated query costs the site a database search, and a form designed for a person choosing one flight was not designed for a crawler choosing thousands. The rate limits of [[crawler-politeness|Politeness and robots.txt]] apply with extra force.

### Rendering scripts

To see a page whose content scripts build, such as a flight-status page that arrives as a "Loading..." shell, as a person sees it, a crawler must run its scripts, by loading the page in a **headless browser**, a browser with no display, and reading the document after the scripts have run. Croft, Metzler and Strohman (2010, §3.2.5, p. 42) note that executing JavaScript "can slow down the crawler significantly and adds complexity to the system", and that a site owner can usually remove the problem by generating links on the server instead.

Google documents its own pipeline (Google Search Central, last updated 4 March 2026). Googlebot fetches a URL, parses the HTML for links, and queues every page that returns status 200 for rendering, whether or not it contains JavaScript, unless a robots meta tag or header forbids indexing. A page may wait in that queue for a few seconds or longer. A headless Chromium then renders the page and runs its scripts, and the rendered HTML is parsed for links again and used for indexing. The same documentation recommends server-side rendering or pre-rendering, noting that "not all bots can run JavaScript". Rendering is thus a second, later pass, run when Google's resources allow.

For a small crawler or a [[monitoring-websites|site monitor]], the alternative is often better. The data a script displays usually comes from a request to the site's own interface, such as `/api/departures?airport=RDU`, which can be fetched directly.

### Sitemaps

The simplest route into the deep web is for the site to list its pages. Croft, Metzler and Strohman (2010, §3.2.6, pp. 43–44) write that the biggest problems in crawling arise because site owners cannot adequately tell crawlers about their sites, and present sitemaps as the remedy. Under the Sitemaps protocol (version 0.90, sitemaps.org), a site publishes an XML file of its URLs, each with optional metadata such as a last-modified date. In 2006 Google, Yahoo and Microsoft announced joint support for the protocol (Schonfeld and Shivakumar, 2009, §1).

A single sitemap file may list up to 50,000 URLs and be at most 50 MB (52,428,800 bytes) uncompressed. A sitemap index file can point to as many as 50,000 sitemaps, and a site may have more than one index. A sitemap may list only URLs on its own host, under the directory where it is placed, and RSS feeds, Atom feeds and plain text files of URLs are accepted in its place. A minimal sitemap with one entry looks like this:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>https://cars.example/listing/48213</loc>
    <lastmod>2026-11-02</lastmod>
  </url>
</urlset>
```

Only `<loc>` is required, a URL of fewer than 2,048 characters. The optional `<lastmod>` gives the date the page itself was last modified, not the date the sitemap was generated, and it lets a crawler skip pages that have not changed since its last visit, as [[crawl-freshness|Freshness and Recrawling]] describes (Croft, Metzler and Strohman, 2010, §3.2.6, p. 44). A product catalog that is reachable only through search can list every product page in its sitemap, and a crawler can then reach them all without filling in a form. A sitemap is named in robots.txt with a `Sitemap:` line or submitted to search engines directly. The protocol promises no indexing: using it "does not guarantee that web pages are included in search engines" (sitemaps.org, home page). Schonfeld and Shivakumar, comparing sitemaps with link discovery over URLs seen at Google, conclude that the two "complement each other very well" (2009, abstract).

One sitemap entry would have let an earlier crawl of this site, reported on 7 November 2026, when it had 77 wiki articles, find the site's unlinked `/wiki/` index page. That page no longer exists (old `/wiki/` addresses now redirect to `/library`), and the site now publishes a sitemap at `/sitemap.xml`, listing every public page and the bibliography's indexable work pages, named in its robots.txt (`app/crawlers.py`, checked 21 December 2026).

## Terms used on this page

- **Deep web** (hidden web, invisible web): content that cannot be reached by following links from pages a crawler already knows. The **surface web** is the rest.
- **Capture-recapture method**: estimating the size of a set from the overlap of two independent samples of it.
- **Surfacing**: computing form submissions in advance and adding their result pages to an ordinary index.
- **Query template**: a choice of the form inputs to vary, its **binding inputs**; the others stay at their defaults. Its **dimension** is the number of binding inputs.
- **Signature**: a fingerprint of a result page's content, blind to formatting, result order, small differences and the submitted values.
- **Distinctness fraction**: distinct signatures divided by submissions for a template. A template is **informative** if the fraction reaches the threshold $\tau$.
- **ISIT**: the search that tests templates of dimension 1 and extends only informative ones.
- **Headless browser**: a browser with no display, run by a program to execute a page's scripts.
- **Sitemap**: a file in which a site lists its URLs for crawlers; a **sitemap index** lists sitemap files.

## Worked problems

Problem 1 is adapted from Manning, Raghavan and Schütze (2008), Exercise 19.7, with new numbers. The others are posed on this page's used-car form and on the Sitemaps limits. The script `deepweb_examples.py` computes and asserts the numbers of all four problems, and the arithmetic this page does on Bergman's figures.

**Problem 1 (relative index sizes, adapted from Manning, Raghavan and Schütze (2008), Exercise 19.7).** Search engines $A$ and $B$ each draw a large number of pages uniformly at random from their own indexes. Of $A$'s pages, 40 percent are present in $B$'s index. Of $B$'s pages, 60 percent are present in $A$'s index. How large is $A$'s index relative to $B$'s? If $B$'s index is known to hold 60 million pages, and both indexes are independent random subsets of one web, how large is that web?

$A$'s index is 1.5 times the size of $B$'s, and the web holds about 150 million pages. Both fractions measure the pages the two indexes share. From $A$'s side the shared pages number $0.40\,\lvert A \rvert$, and from $B$'s side $0.60\,\lvert B \rvert$. Setting them equal,

$$0.40\,\lvert A \rvert = 0.60\,\lvert B \rvert, \qquad \frac{\lvert A \rvert}{\lvert B \rvert} = \frac{0.60}{0.40} = 1.5.$$

The smaller fraction belongs to the larger index: a large index has more pages for the other engine to lack. The two fractions alone give no absolute size. With $\lvert B \rvert = 60$ million, $\lvert A \rvert = 90$ million, and the shared pages number $0.60 \times 60 = 36$ million. Under independence, $W \approx \lvert A \rvert\,\lvert B \rvert / \lvert A \cap B \rvert = 90 \times 60 / 36 = 150$ million. As a check, $B$ then holds $60/150 = 0.40$ of the web, which is the fraction of $A$'s pages found in $B$, as independence requires. If the two engines favor the same pages, 150 million is too small.

**Problem 2 (counting templates and submissions).** For the used-car form, how long does the template {make, style, year} take to submit at one request every 10 seconds? How many templates does a form with 8 inputs have, and how many of them have dimension 3 or less?

The template takes 17.8 hours, and an 8-input form has 255 templates, 92 of dimension 3 or less. The template binds all three menus, so it generates $40 \times 8 \times 20 = 6{,}400$ submissions. At 10 seconds each that is 64,000 seconds, or $64{,}000/3{,}600 = 17.8$ hours.

A template is a non-empty set of binding inputs. A form with $n$ inputs has $2^n$ subsets of inputs, one of them empty, so $2^n - 1$ templates: $2^8 - 1 = 255$ for 8 inputs. Those of dimension 3 or less number

$$\binom{8}{1} + \binom{8}{2} + \binom{8}{3} = 8 + 28 + 56 = 92.$$

Restricting to dimension 3 removes almost two thirds of the templates of an 8-input form, and far more of the submissions, since the templates removed are the ones that bind the most inputs. The same count for 6 inputs gives $6 + 15 + 20 = 41$, the figure in Madhavan and colleagues' Table 3.

**Problem 3 (the informativeness test, run in full).** A synthetic car database holds 3,000 records, each with one of 40 makes, 8 body styles and 20 years. Makes are unevenly popular, and styles and years are uniform. The form's default for make matches no record, and its defaults for style and year mean "any". A result page lists at most 10 records, and its signature is that list. Run ISIT with $\tau = 0.25$, a limit of dimension 3 and a limit of 10,000 submissions per template.

ISIT tests 6 of the 7 possible templates and finds 4 informative. The script generates the database from a fixed seed, submits every query of each template, and counts distinct signatures:

| Template | Submissions $\lvert G \rvert$ | Distinct pages $\lvert S \rvert$ | Ratio | Verdict |
|---|---|---|---|---|
| {make} | 40 | 40 | 1.000 | informative |
| {style} | 8 | 1 | 0.125 | uninformative |
| {year} | 20 | 1 | 0.050 | uninformative |
| {make, style} | 320 | 310 | 0.969 | informative |
| {make, year} | 800 | 652 | 0.815 | informative |
| {make, style, year} | 6,400 | 1,781 | 0.278 | informative |

ISIT begins with the three templates of dimension 1. Only {make} passes: every make returns its own list, while every style and every year, submitted with the default make, returns the one empty page. The algorithm then extends {make} by each other input, giving {make, style} and {make, year}. Both pass, with ratios below 1 because some combinations of a rare make with a given style or year have no car and return the empty page. Extending either gives the single template of dimension 3. Its 6,400 submissions are under the limit, and 1,781 distinct pages give a ratio of 0.278, slightly above $\tau$. With 3,000 cars spread over 6,400 combinations, at least 3,400 combinations hold no car, and all of them return the same empty page.

The one template ISIT never tests is {style, year}, which extends no informative template. On a form this small the saving is slight. On the forms with 6 inputs in the paper's experiments it was 17.43 tested out of 63. The run here also submits every query of a template, 7,588 in all, where Madhavan and colleagues test a large template on a sample of 200 submissions (§4.3).

**Problem 4 (sitemap files for a catalog).** A product catalog has 2.3 million product pages, reachable only through its search form. How many sitemap files does it need, and how many URLs can a single sitemap index cover?

The catalog needs 46 sitemap files, and one index covers up to 2.5 billion URLs. A sitemap file lists at most 50,000 URLs, so the catalog needs $\lceil 2{,}300{,}000 / 50{,}000 \rceil = 46$ files, provided each also stays under 50 MB uncompressed. One sitemap index file lists them all, since it may point to as many as 50,000 sitemaps. At that limit a single index covers $50{,}000 \times 50{,}000 = 2.5$ billion URLs. With the index named in robots.txt, a crawler can fetch all 2.3 million pages without submitting the form once.

## What links do not reveal must be asked for or declared

A crawler knows only what links reveal. Everything else it must ask for, by submitting a form; run, by rendering the scripts that build a page; or be told, by a sitemap. Asking is costly and partial: a form's combinations can run to hundreds of millions, so Madhavan and colleagues surfaced only the result pages of templates that passed the informativeness test, on average a few hundred URLs per form (§1), and on the 12 sites whose records they could count they reached more than half the records on 11. Running scripts is a second pass over pages already fetched, and a slow one (Croft, Metzler and Strohman, 2010, §3.2.5). Being told needs neither guessing at a form's inputs nor running a page's scripts, and only a site that wants its pages found will tell. Private content stays out of reach by design.

Counting what links do not reveal meets a related limit. A size beyond the crawl is estimated from the overlap of samples, and samples drawn by engines that favor well-linked pages, or by directories that chose their listings, share more than independent samples would. By their authors' own arguments, the estimates, from Bharat and Broder's 200 million pages to Bergman's deep web sites, are floors rather than counts.

Before writing code to extract pages built for people, a crawler's builder can check whether the site offers a sitemap, a feed or an interface intended for programs; that is this site's advice, because the site knows its own pages. [[monitoring-websites|Monitoring Websites]] applies it to a small program that watches a few pages for changes. [[crawl-freshness|Freshness and Recrawling]] derives how often to revisit pages under a fixed budget of fetches, the decision that a sitemap's last-modified dates inform. [[distributed-crawling|Distributed Crawling and Connectivity Servers]] divides a crawl, with every route above added to it, among many machines.

## References

- Bergman, M. K. (2001). The deep web: Surfacing hidden value. *Journal of Electronic Publishing*, 7(1). Consulted in BrightPlanet's white-paper copy dated 24 September 2001; locations are its section headings, tables and notes.
- Bharat, K., and Broder, A. (1998). A technique for measuring the relative size and overlap of public Web search engines. *Computer Networks and ISDN Systems*, 30(1–7), 379–388. WWW7 proceedings version (HTML).
- Chang, K. C.-C., He, B., and Zhang, Z. (2005). Toward large scale integration: Building a MetaQuerier over databases on the Web. In *Proceedings of the Second Biennial Conference on Innovative Data Systems Research (CIDR 2005)*.
- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, §3.2.5 (pp. 41–43), §3.2.6 (pp. 43–44) and chapter 3, References and Further Reading (p. 69). Addison-Wesley. Authors' PDF edition; page numbers follow it.
- Google Search Central (2026). *Understand the JavaScript SEO basics*. Google developer documentation, last updated 4 March 2026. developers.google.com/search/docs/crawling-indexing/javascript/javascript-seo-basics. Accessed 21 December 2026.
- He, B., Patel, M., Zhang, Z., and Chang, K. C.-C. (2007). Accessing the deep web. *Communications of the ACM*, 50(5), 94–101. Cited from Croft, Metzler and Strohman (2010, p. 69).
- Madhavan, J., Ko, D., Kot, Ł., Ganapathy, V., Rasmussen, A., and Halevy, A. (2008). Google's deep web crawl. *Proceedings of the VLDB Endowment*, 1(2), 1241–1252.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 19.5 and Exercise 19.7. Cambridge University Press. Online edition (2009); section and exercise numbers checked against it.
- Raghavan, S., and Garcia-Molina, H. (2001). Crawling the hidden web. In *Proceedings of VLDB 2001*, 129–138.
- Schonfeld, U., and Shivakumar, N. (2009). Sitemaps: Above and beyond the crawl of duty. In *Proceedings of the 18th International World Wide Web Conference (WWW 2009)*, 991–1000.
- Sitemaps.org (2016). *Sitemaps XML format*, protocol version 0.90. Last updated 21 November 2016. www.sitemaps.org/protocol.html; home page last updated 17 April 2020. Accessed 21 December 2026.
