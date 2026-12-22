---
title: Monitoring Websites
summary: How a small program watches a few chosen pages for changes without burdening the sites. Feeds, interfaces, sitemaps and notifications to look for first; a monitor in five steps (robots.txt, a conditional request, a CSS selector, a hash of the selected text, saved state), tested on a local page whose timestamp, price and markup change in turn; what an exact fingerprint of one element misses; why a check every I hours notices a change arriving at random after I/2 on average, and what each interval costs for a weekly change; running a monitor politely; worked problems on intervals, guarantees and changes merged between checks.
tags: information retrieval, web crawling, Python, monitoring
parent: web-crawling
---

A website monitor fetches chosen pages on a schedule and reports changes to the watched part of each. The site's `monitor.py` checks robots.txt, sends saved validators so that a page whose validator is unchanged costs a bodiless 304 response, and hashes only the element a CSS selector picks out. Tested on a local page, it ignored a changed timestamp, reported a price falling from 20 to 18 dollars, and warned when its selector matched nothing. If changes arrive as a Poisson process, a change waits half the check interval on average, whatever the change rate: for a weekly change, 30 minutes with hourly checks (8,760 a year), 12 hours with daily ones (365). Limits: changes on a timetable break this rule, and changes between two checks are reported as one.

A test page shows a price, 20 dollars, in an element with the id `price`, and above it the time the page was generated. A program that saves the whole page and compares it with the next copy finds a difference whenever the timestamp moves, though the price has not changed. What the program should report is narrower: nothing when only the timestamp moves, a change when the price falls to 18 dollars, and a warning when the markup changes so that the element holding the price is gone. It must also decide how often to look, because a change stays unseen until the next check, and every check is a request to a server that belongs to someone else.

A **website monitor** is a program that fetches a fixed list of pages on a schedule and reports when the part of each page that matters has changed. It follows no links, so it has no frontier to order and cannot be caught by the spider traps that Manning, Raghavan and Schütze (2008, §20.1.1) require a crawler to withstand. The other duties remain. The same section requires politeness, and §20.1.2 asks that a crawler revisit pages, crawling each "with a frequency that approximates the rate of change of that page". For a monitor that revisit is the whole job, and its interval is set less by the page's rate of change than by how long a change may wait.

This page assumes rate limits and robots.txt from [[crawler-politeness|Politeness and robots.txt]], the Poisson model of page changes and the estimate of a change rate from [[crawl-freshness|Freshness and Recrawling]], and fingerprints from [[near-duplicate-detection|Near-Duplicate Detection]]; [[poisson-processes|The Poisson Process]] proves the property of Poisson times that the delay argument uses. It is the home of the website monitor, its test, and the arithmetic of check intervals: the mean delay before a change is noticed, the share of checks that find one, and changes merged between checks. It follows RFC 9110 (Fielding, Nottingham and Reschke, 2022) for conditional requests, RFC 9309 (Koster, Illyes, Zeller and Sassman, 2022) for robots.txt, and Manning, Raghavan and Schütze (2008, §20.1). The scripts are `monitor.py`, `monitor_test.py` and `monitor_schedule.py` in `tools/experiments/crawling/`.

## Sources written for programs come before the page

A page written for people is an unstable thing for a program to read: its markup can change whenever the site is redesigned, and a monitor that reads it must decide for itself which differences count. Before writing code against a page, it pays to look for a source written for programs, which says what changed in a form meant to be read by machines:

- **Feeds.** A news site, blog or release page may offer an RSS or Atom feed. The HTML Standard (WHATWG, 2026, §4.6.8.1) has a page announce its feed with a `link` element whose `rel` is `alternate` and whose `type` is `application/rss+xml` or `application/atom+xml`, so a program finds it in the page's head. In Atom, every entry carries exactly one `id` and one `updated` date (Nottingham and Sayre, 2005, §4.1.2), and `updated` marks "the most recent instant in time when an entry or feed was modified in a way the publisher considers significant" (§4.2.15).
- **Interfaces.** Some sites offer an API, a documented interface that returns data, often as JSON. A page that builds its content with JavaScript gets its data either from the HTML it was sent or from further requests, which a browser's developer tools list. An undocumented interface found that way can change without notice, since the site never documented it for outside use.
- **Sitemaps.** A sitemap lists a site's URLs, each with an optional `lastmod` date that the protocol says "must be set to the date the linked page was last modified, not when the sitemap is generated" (sitemaps.org, 2016). A site can name its sitemap in robots.txt with a `Sitemap:` line, a record that RFC 9309 (§2.2.4) lets crawlers read although it is not part of the robots.txt protocol.
- **Notifications.** WebSub (Genestoux and Parecki, 2026) turns polling around. A subscriber gives a hub a callback URL (§5.1), and the hub sends new and updated content to that URL when the publisher reports a change (§7), so no request is wasted on a page that has not changed.

Feeds, sitemaps and notifications replace the monitor's own comparison with the publisher's. Atom's `updated` date changes only for modifications the publisher "considers significant", so the publisher has already decided which changes count, the decision a monitor otherwise makes with a CSS selector. The answer is only as good as the publisher's practice: a feed that is not updated misses changes, and a `lastmod` set when the sitemap is generated gives the sitemap's date, not the page's.

Robots.txt is not the only statement of a site's wishes. RFC 9309 (§1) says its rules "are not a form of access authorization", and a site's terms of service may forbid automated access that its robots.txt does not exclude. The HTML Standard (§4.6.8.25) defines a link type, `terms-of-service`, that a page can use to point to them. Where no source for programs exists and the terms allow it, the monitor reads the page.

## A monitor in five steps

A monitor of one page runs five steps on a schedule, each run starting from the state the last run saved:

1. **Check robots.txt** (Koster, Illyes, Zeller and Sassman, 2022) and stop if the page is disallowed.
2. **Fetch the page conditionally** (Fielding, Nottingham and Reschke, 2022, §13), sending back the `ETag` and `Last-Modified` values saved from the last fetch in `If-None-Match` and `If-Modified-Since` headers. If the server answers 304 (Not Modified), stop: the condition showed that the saved copy is still current, and the server did not transfer the page (§15.4.5).
3. **Extract the part that matters** with a CSS selector, and normalize its whitespace.
4. **Fingerprint it** with a hash, and compare the hash with the saved one.
5. **Save the new state**, with the validators and a copy of the text, and **report** any change.

The validators of step 2 are defined in RFC 9110 §8.8: an `ETag` is an identifier the server gives one version of a page, and `Last-Modified` the time the server believes it last changed. When a request carries both conditions, the server must ignore `If-Modified-Since` (§13.1.3), so the `ETag` decides.

Step 3 is the decision the design turns on. Whole pages change for reasons a monitor does not care about: timestamps, advertisements, rotating recommendations, hidden security tokens in forms. On a page with a timestamp, a fingerprint of the whole page would report a change on every visit after the timestamp moved, and so would a server's validator, which describes the whole page. A fingerprint of the one watched element reports only changes to it.

This site shows the gap between the two comparisons in its own headers. Its pages carry a weak `ETag` computed from the page's body together with the site's content generation and suppression version (`_revalidate` in `app/responses.py`, read on 21 December 2026). A matching `If-None-Match` earns a 304, because RFC 9110 has servers compare tags for that header by the weak comparison (§13.1.2). But when new content is published anywhere on the site, the generation changes and so does the tag of every page, including pages whose text did not change. A monitor's conditional request for such a page is then answered 200, and only the monitor's own fingerprint says that the watched part is the same.

The core of `tools/experiments/crawling/monitor.py` puts the five steps into code, using the `requests` package and Beautiful Soup (`beautifulsoup4`; Richardson, n.d.):

```python
AGENT = "omnipedia-monitor/0.1 (+https://omnipedia.tech)"

def check(url, selector=None, state_file="monitor_state.json"):
    path = Path(state_file)
    state = json.loads(path.read_text()) if path.exists() else {}
    old = state.get(url, {})
    if not allowed(url):                      # robots.txt check
        return "disallowed by robots.txt"

    headers = {"User-Agent": AGENT}
    if "etag" in old: headers["If-None-Match"] = old["etag"]
    if "last_modified" in old: headers["If-Modified-Since"] = old["last_modified"]
    r = requests.get(url, headers=headers, timeout=20)
    if r.status_code == 304:
        return "not modified (304)"
    r.raise_for_status()

    soup = BeautifulSoup(r.text, "html.parser")
    part = soup.select_one(selector) if selector else soup.body or soup
    if part is None:
        return f"selector {selector!r} matched nothing; the page layout may have changed"
    text = " ".join(part.get_text(" ").split())
    digest = hashlib.sha256(text.encode()).hexdigest()
    # ... save digest, text, and the new validators, then compare with old["digest"]
```

The function `allowed` fetches robots.txt and reads its status code as RFC 9309 directs (§2.3.1.3 and §2.3.1.4). A 4xx status leaves no rules, so every page is allowed. A 5xx status disallows the site. A network failure raises an exception that ends the run before the page is requested. A saved state holds, for each URL, the hash, the time of the check, the first 2,000 characters of the text and the validators.

## Testing the monitor on a local page

The monitor was tested on a page served from the same machine, by `monitor_test.py`, on 21 December 2026 (Python 3.11.0, `requests` 2.32.4, `beautifulsoup4` 4.13.4). The test server answers only on 127.0.0.1. It serves a robots.txt that allows everything and one page holding a timestamp and a price in an element with the id `price`. With the page it sends an `ETag` made from a SHA-256 hash of the whole page, and it answers a matching `If-None-Match` with 304. The test runs `check` five times with the selector `#price`, changing the page between runs:

| Run | What happened to the page | Result |
|---|---|---|
| 1 | first visit | baseline saved |
| 2 | nothing | not modified (304), no body transferred |
| 3 | a timestamp elsewhere on the page changed | fetched (200), watched content unchanged |
| 4 | the price changed from 20 to 18 dollars | change reported, with old and new text |
| 5 | the markup changed, and no element has the id `price` | layout-change warning |

**Example (a change elsewhere on the page).** In run 3 only the timestamp changed. The page's bytes differed, so its `ETag` differed and the server sent it in full with status 200. The monitor reported no change, because its fingerprint covers only the `#price` element, which still read "20 dollars". In run 4 the same path ended in a report: "was '20 dollars', now '18 dollars'".

Run 5 covers the failure a monitor that reads pages cannot prevent: when a site changes its markup, the selector can stop matching. `monitor.py` treats that as an error to report, and saves no state, so it warns again on every run until the selector is fixed. A monitor that treated "nothing found" as empty text would report one change, from the price to nothing, and from then on compare empty text with empty text, watching nothing without saying so.

The same script also checks three cases from the next section on further test pages: an element sent empty and filled by a script, and two changes of whitespace. The test also counts requests in the five runs. The server received five requests for robots.txt and five for the page, one 304 among them: `monitor.py` reads robots.txt afresh on every check, so each check costs two requests.

## What a fingerprint of one element misses

A fingerprint of the selected text answers one question: is this text, after whitespace is normalized, exactly what it was? Four properties of that question decide what the monitor sees and what it misreads.

A hash registers every change to the text, however small. A price rewritten from "20 dollars" to "20.00 dollars" is reported as a change, while extra spaces and line breaks beside the whitespace already there, or at the ends of the element, are not, because runs of whitespace are collapsed to one space and the ends trimmed before hashing. A space added inside a word, as in "20dollars" to "20 dollars", is a change. `monitor_test.py` checks both cases. [[near-duplicate-detection|Near-Duplicate Detection]] builds the opposite tool, shingles and MinHash, which measure how much two texts overlap so that small edits can be tolerated. For a small element such as a price, reporting every change is the point, and an exact hash does that. A monitor of a long passage that should ignore small edits would need the resemblance measures instead.

Only the text is compared. `get_text` drops tags and attributes, so a change to a link's target or an image's source inside the watched element leaves the fingerprint as it was.

Only the first match is watched. Beautiful Soup's `select_one` "finds only the first tag that matches a selector" (Richardson, n.d., "CSS selectors through the .css property"). If the selector matches several elements, such as every item of a list, an item inserted at the top becomes the watched one, and the monitor reports a change to the first item that is really an insertion above it.

Content built by scripts is missing altogether. If the watched content does not appear in the HTML the server sends, the page builds it with JavaScript. Where the server sends no element the selector can match, `monitor.py` gives the same warning as run 5, so a layout-change warning has two possible causes, and the second is found by viewing the HTML the server sent. Where the server sends the element empty and a script fills it, the selector matches, and the monitor compares empty text with empty text without a warning. In `monitor_test.py`, a price changed from 20 to 18 dollars inside such a script was reported as "selected content unchanged". The cheaper remedy is the data request the page itself makes. Rendering the page with a headless browser, through a library such as Playwright, runs the page's scripts and makes the requests they make, so each check costs the monitor a browser and the site every request the page triggers, not one. [[deep-web|The Deep Web]] treats rendering as one route into content that links alone cannot reach.

## How often to check: half the interval, whatever the change rate

How often to check is a trade between two quantities: how long a change goes unnoticed, and how many requests the monitor makes. Suppose the watched element changes at random times, as a Poisson process with rate $\lambda$, the model of page changes that [[crawl-freshness|Freshness and Recrawling]] uses. The monitor checks at fixed times, every $I$ hours. The **delay** of a change is the time from the change to the first check after it.

**Example (a faster-changing element).** With hourly checks, a change that comes once a week waits 30 minutes on average. If the element changed twice a day instead, hourly checks would not notice each change sooner: the mean delay is still 30 minutes. In a simulation of hourly checks with changes twice a day, the median of the mean delays over 30 runs of one simulated year each was 29.9 minutes (interquartile range 29.5 to 30.5).

The reason is that the change rate decides how many changes fall between two checks, not where they fall. Take any interval between two checks. By the theorem on conditional uniformity in [[poisson-processes|The Poisson Process]] (Theorem 3), given that $n$ changes fell in the interval, their times are distributed as $n$ independent times uniform over the interval, sorted. So each change, taken alone, is equally likely to fall anywhere in the interval, and a change that falls $x$ hours before the next check waits $x$ hours. With $x$ uniform on $(0, I)$, the mean delay is

$$\frac{1}{I}\int_0^I x\,dx = \frac{I}{2}.$$

Nothing in the derivation used $\lambda$. In words: a change waits on average half the interval between checks, however often the page changes.

The number of requests is $8{,}760 / I$ checks a year, for a year of 8,760 hours. The change rate sets what fraction of them find anything: a check finds a change when at least one change fell in the $I$ hours before it, which happens with probability $1 - e^{-\lambda I}$. For an element that changes once a week on average, $\lambda = 1/168$ per hour. `monitor_schedule.py` computes the table below for that element, and simulates the delay in 30 seeded runs of one simulated year each; the last column gives the median of the 30 runs' mean delays, with the interquartile range in parentheses.

| Check every | Checks a year | Checks that find a change | Mean delay, $I/2$ | Simulated mean delay |
|---|---|---|---|---|
| 5 minutes | 105,120 | 0.05% | 2.5 minutes | 2.6 min (2.4 to 2.7) |
| 1 hour | 8,760 | 0.6% | 30 minutes | 29.4 min (28.0 to 30.6) |
| 6 hours | 1,460 | 3.5% | 3 hours | 181.1 min (174.4 to 193.0) |
| 1 day | 365 | 13.3% | 12 hours | 709.0 min (691.6 to 760.0) |

Going from daily to five-minute checks multiplies the requests by 288 to cut the mean delay from 12 hours to 2.5 minutes, and 99.95 percent of the five-minute checks find nothing. Whether that is worth it depends on what a delay costs, a concert ticket going on sale against a policy document being revised. The table makes the price visible. Conditional requests lower the price of the empty checks, since a 304 response carries no body, though each still costs the server a request.

The number of checks that find a change falls short of the number of changes as the interval grows, because changes in the same interval are found by one check. A year holds $365/7 = 52.1$ weekly changes on average, and daily checks find a change on 48.6 days of it. Problem 3 under Worked problems counts these merged changes and corrects for them.

The rule $I/2$ needs changes that fall at times unrelated to the checks, which the Poisson model supplies. Changes on a timetable break it. A page updated every day at 09:00 and checked daily at 09:05 waits 5 minutes every time; checked daily at 08:55 it waits 23 hours 55 minutes every time. Neither is the 12 hours of the rule. If the monitor's first check is placed at a random moment, each change's delay is again uniform on $(0, I)$ whatever the pattern of changes, so $I/2$ is what a monitor can expect when it knows nothing of the page's timetable. A monitor that knows the timetable does better by checking shortly after the update.

In the site's reading, this is where a monitor parts from a search engine's crawler. A crawler keeping an index fresh weighs how often each page changes, as Manning, Raghavan and Schütze (2008, §20.1.2) ask. For a monitor judged by its delay, the change rate drops out of the mean: the interval is chosen from the delay that can be tolerated, and the change rate decides only how many checks come back empty and how many changes merge.

## Running a monitor politely

A monitor makes the same request again and again, for months, so the costs of [[crawler-politeness|Politeness and robots.txt]] recur with every check.

**Run it from a scheduler, not a loop.** cron on Linux or macOS, or Task Scheduler on Windows, starts each run as its own process. An exception, such as the one `monitor.py` raises on a failed request, then ends one run and not the monitor.

**Identify the monitor.** A `User-Agent` that names the program and gives a way to reach its operator lets the site's operator see what is visiting. `monitor.py` sends `omnipedia-monitor/0.1 (+https://omnipedia.tech)`.

**Back off when asked.** Status 429 (Too Many Requests) means the client "has sent too many requests in a given amount of time" (Nottingham and Fielding, 2012, §4), and 503 (Service Unavailable) a temporary overload or maintenance (Fielding, Nottingham and Reschke, 2022, §15.6.4). Either may carry a `Retry-After` header saying how long to wait (§10.2.3). `monitor.py` does not back off: `raise_for_status` raises on either status, the run ends, and the next scheduled run comes at the usual interval without reading `Retry-After`. A monitor that checks often should skip its runs until the requested time has passed, and wait longer after repeated failures rather than retry at once.

**Cache robots.txt.** RFC 9309 (§2.4) lets a crawler cache robots.txt and says it "SHOULD NOT use the cached version for more than 24 hours", unless the file is unreachable. `monitor.py` fetches the file on every check, as its test counted. An hourly monitor that kept the file for 24 hours would request it 365 times a year instead of 8,760.

**Know the parser's version.** Python's `urllib.robotparser` applied the first matching rule rather than the longest, and ignored wildcards in paths, until the change "Support RFC 9309 in urllib.robotparser" (issue gh-138907) shipped in Python 3.15.0 beta 1 (7 May 2026), 3.14.5 (10 May 2026) and 3.13.14 (10 June 2026) (Python Software Foundation, 2026). On older versions it can be stricter or more permissive than the standard, as [[crawler-politeness|Politeness and robots.txt]] shows on an example file. The test above ran on Python 3.11.0, which has the older parser, so on a file whose rules overlap, reading the target's robots.txt by eye is a sensible precaution.

**Keep history if it matters.** A JSON file of last states, as `monitor.py` keeps, is enough to report changes. A small SQLite table of every observed version, with its time, shows when and how often something changed, and the `difflib` module of Python's standard library shows what changed between two versions. A count of checks and of checks that found a change is also what the estimate of a change rate needs (Problem 3 under Worked problems).

## Terms used on this page

- **Website monitor:** a program that fetches a fixed list of pages on a schedule and reports changes to the part of each page that matters.
- **Validator:** a value a server sends with a page so that a later request can ask whether it changed: an `ETag` (an identifier of one version of the page) or a `Last-Modified` time (RFC 9110, §8.8). A **weak** `ETag` may stay the same across changes the server considers insignificant (§8.8.1).
- **Conditional request:** a request carrying a saved validator in `If-None-Match` or `If-Modified-Since`, answered with 304 (Not Modified) and no body when the condition shows the page unchanged.
- **CSS selector:** a pattern such as `#price` that picks elements out of an HTML page by tag, id, class or position.
- **Fingerprint:** here, a SHA-256 hash of the selected text after whitespace is normalized; equal fingerprints mean the text is the same.
- **Delay:** the time from a change to the first check after it.
- **Poisson process:** a model of changes arriving independently at random times at an average rate $\lambda$; [[poisson-processes|The Poisson Process]] gives its definitions and properties.

## Worked problems

These problems use the schedule model above: the watched element changes as a Poisson process, and the monitor checks every $I$ hours. Their numbers are computed and asserted in `monitor_schedule.py`.

**Problem 1 (an interval for a wanted delay).** The watched element changes about once a week. How often must the monitor check for a change to be noticed within 10 minutes on average, and what does that cost?

The mean delay is $I/2$, so $I/2 \le 10$ minutes needs $I \le 20$ minutes. A year of 8,760 hours then holds $8{,}760 \times 3 = 26{,}280$ checks. A check finds a change with probability $1 - e^{-\lambda I}$, with $\lambda = 1/168$ per hour and $I = 1/3$ hour, which is $1 - e^{-1/504} = 0.00198$. About 0.2 percent of the checks find anything: 52.09 of the 26,280 a year on average, nearly one for each of the year's 52.14 changes ($365/7$), because at 20-minute intervals two changes seldom fall between the same pair of checks.

**Problem 2 (a guarantee for most changes).** With what interval are 95 percent of changes noticed within one hour?

The delay of a change is uniform between 0 and $I$. If $I \le 1$ hour, every change is noticed within the hour. If $I > 1$, the delay is at most 1 hour with probability $1/I$. Requiring $1/I \ge 0.95$ gives $I \le 1/0.95 = 1.053$ hours, about 63 minutes. An hourly check therefore does better than asked: it notices every change within the hour, with a mean delay of 30 minutes. The average and the guarantee are different questions. A mean delay of one hour would allow $I = 2$ hours, under which only half of the changes are noticed within the hour.

**Problem 3 (changes the monitor cannot tell apart).** An element changes twice a day on average and is checked every 6 hours. What fraction of checks find a change? How often does one check hide more than one change? What change rate would the monitor infer from its reports?

Here $\lambda = 1/12$ per hour and $I = 6$ hours, so $\lambda I = 0.5$ changes are expected between checks. The number of changes in one interval has a [[poisson-distribution|Poisson distribution]] with mean 0.5.

- A check finds a change unless there were none: $1 - e^{-0.5} = 0.393$.
- An interval holds two or more changes with probability $1 - e^{-0.5}(1 + 0.5) = 1 - 0.6065 \times 1.5 = 0.090$. In those intervals the monitor reports one change where there were several.
- Per interval, 0.5 changes happen and 0.393 reports are made, so there are $0.5/0.393 = 1.27$ changes for each report, and $1 - 0.393/0.5 = 21$ percent of the changes are never reported separately (ratios computed from the unrounded value of $1 - e^{-0.5}$).

Counting reports gives a naive rate of $0.393$ per 6 hours, or $1.57$ changes a day, below the true 2. The correction of [[crawl-freshness|Freshness and Recrawling]] recovers the true rate from the same fraction $p$ of checks that find a change, as $-\ln(1 - p)/I$. Here $1 - p = e^{-0.5}$ exactly, so the estimate is $0.5/6 = 1/12$ per hour, which is 2 a day. A monitor that keeps a count of its checks and of the checks that found a change can therefore estimate how often its page really changes, and choose its interval with that rate in view.

## A monitor reports only what it compares, at the moments it looks

A monitor's report is the difference between two samples of a page: the part its selector picks out, compared exactly, at the moments it checks. The selector decides what counts as a change, which is why the test page's moving timestamp went unreported while the price's fall from 20 to 18 dollars was reported, and why markup without the watched id left the monitor with nothing to compare. A server's validator compares a different sample, the whole page and on this site the content generation too, so a 200 response does not mean the watched part changed. The interval decides when a change is seen: for changes at random times, after half the interval on average, whatever the change rate, and with changes that fall between the same two checks merged into one report. A feed, a sitemap or a notification hands the choice of what counts to the publisher.

[[crawl-freshness|Freshness and Recrawling]] takes the schedule from one page to many: how a fixed budget of visits is best divided among pages that change at different rates, and how a change rate is estimated from visits. [[poisson-processes|The Poisson Process]] derives how precise that estimate is and the visit interval that makes it most precise. [[near-duplicate-detection|Near-Duplicate Detection]] gives the comparisons that tolerate small edits, which an exact hash does not. [[crawler-politeness|Politeness and robots.txt]] gives the rate limits and the robots.txt rules a monitor's requests answer to, and [[deep-web|The Deep Web]] the routes into pages whose content is built by scripts.

## References

- Fielding, R., Nottingham, M., and Reschke, J. (Eds.) (2022). *HTTP Semantics*. RFC 9110, Internet Engineering Task Force. Sections 8.8 (validators), 10.2.3 (Retry-After), 13 (conditional requests), 15.4.5 (304) and 15.6.4 (503).
- Genestoux, J., and Parecki, A. (Eds.) (2026). *WebSub*. W3C Recommendation, 2 June 2026. World Wide Web Consortium. https://www.w3.org/TR/2026/REC-websub-20260602/. Sections 5.1 and 7.
- Koster, M., Illyes, G., Zeller, H., and Sassman, L. (2022). *Robots Exclusion Protocol*. RFC 9309, Internet Engineering Task Force. Sections 1, 2.2.4, 2.3.1 and 2.4.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 20.1.1 and 20.1.2. Cambridge University Press. Online edition (2009); the section numbers are those of the print edition.
- Nottingham, M., and Fielding, R. (2012). *Additional HTTP Status Codes*. RFC 6585, Internet Engineering Task Force. Section 4 (429).
- Nottingham, M., and Sayre, R. (Eds.) (2005). *The Atom Syndication Format*. RFC 4287, Internet Engineering Task Force. Sections 4.1.2 and 4.2.15.
- Python Software Foundation (2026). *Changelog*. Python documentation. docs.python.org/3/whatsnew/changelog.html, docs.python.org/3.14/whatsnew/changelog.html and docs.python.org/3.13/whatsnew/changelog.html (accessed 21 December 2026). The entry for issue gh-138907 appears under Python 3.15.0 beta 1 (released 7 May 2026), 3.14.5 (10 May 2026) and 3.13.14 (10 June 2026).
- Richardson, L. (n.d.). *Beautiful Soup Documentation*, for Beautiful Soup 4.15.0. crummy.com/software/BeautifulSoup/bs4/doc/ (accessed 21 December 2026).
- sitemaps.org (2016). *Sitemaps XML format*. https://www.sitemaps.org/protocol.html. Last updated 21 November 2016.
- WHATWG (2026). *HTML Living Standard*, sections 4.6.8.1 (link type "alternate") and 4.6.8.25 (link type "terms-of-service"). https://html.spec.whatwg.org/multipage/links.html (accessed 21 December 2026).
