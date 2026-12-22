---
title: Freshness and Recrawling
summary: How often a crawler should revisit each page when its fetches are limited. What the measurement studies found about how pages change and how far the Poisson model fits them; freshness and age of a copy derived and checked by simulation; why visiting pages in proportion to their change rates never beats visiting them equally, with Cho and Garcia-Molina's convexity proof, worked on two pages changing 9 times and once a day; the optimal rates from a Lagrange multiplier, which skip pages that change too fast; estimating a change rate from detected changes; and conditional requests, sitemaps and notifications, with this site's own validators. Four worked problems.
tags: information retrieval, web crawling, freshness
parent: web-crawling
---

When a page changes as a Poisson process and is revisited at fixed intervals, its copy is fresh a fraction $(1 - e^{-r})/r$ of the time, with $r$ the expected changes between visits: 0.632 when visits match changes. Under a fixed budget, visiting pages in proportion to their change rates is never fresher than visiting them equally, which Cho and Garcia-Molina prove for any rates: for pages changing 9 times and once a day with 10 visits, 0.632 against 0.685. The best division equalizes what one more visit buys (6.89 and 3.11 visits, 0.707) and skips pages changing too fast. From changes detected at $X$ of $n$ visits $I$ days apart, the rate estimate is $-\ln(1 - X/n)/I$. Limits: the model was confirmed only for moderately changing pages, and minimizing age favors fast pages.

Web pages change at very different rates. When Cho and Garcia-Molina (2000a, §2 and §3.1) fetched about 720,000 pages from 270 popular sites every day from 17 February to 24 June 1999, more than 20 percent of the pages had changed at every visit, while more than half of the pages at educational and government sites did not change once in the four months. A crawler that keeps copies of such pages can afford only so many fetches a day for revisiting them. The natural plan is to revisit each page about as often as it changes, and a standard textbook gives it: a crawler "should be able to crawl a page with a frequency that approximates the rate of change of that page" (Manning, Raghavan, and Schütze, 2008, §20.1.2). Cho and Garcia-Molina began from the same expectation: "Intuitively, one may suspect that the crawler should revisit a page more often, when it changes more often" (2000a, §4.3). Their analysis found that it holds only up to a point, and that visiting in proportion to change is never fresher than visiting equally. Take the two pages they used, one changing 9 times a day and one once a day, with 10 visits a day to share (2000b, §5.2). Under the Poisson model, by the site's computation, visiting in proportion, 9 and 1, keeps the two copies fresh 63.2 percent of the time on average; visiting equally, 5 and 5, keeps them fresh 68.5 percent.

A copy is **fresh** when it is identical to the live page, and **recrawling** is fetching a page again to bring its copy up to date. Freshness matters because a search engine can return a page only in the form in which it last fetched it: a stale copy may be ranked for words the page no longer contains, or shown with a snippet that no longer matches. Keeping copies fresh is one of the features a crawler should provide (Manning, Raghavan, and Schütze, 2008, §20.1.2), and with a fixed budget of fetches it becomes a problem of allocation: which pages get the visits.

This page assumes the crawl loop and the features of a crawler from [[what-a-web-crawler-does|What a Web Crawler Does]] and the Poisson distribution from [[poisson-distribution|The Poisson Distribution]]. It is the library's home of the freshness and age of a crawled copy, the allocation of revisits under a budget, and the estimate of a change rate from visits that see only whether a page changed. It follows Cho and Garcia-Molina (2000a, 2000b) and Manning, Raghavan, and Schütze (2008, §20.1.2 and §20.2.3). Every number the site computes here comes from `tools/experiments/crawling/freshness_math.py`, and the figures from `tools/figures/crawl-freshness.py`, both in the site's repository.

## How pages change

Studies that fetched the same pages again and again found that pages change at very different rates, and that a page's past changes are a good guide to its future ones. Cho and Garcia-Molina's daily crawl took up to 3,000 pages a site; more than 40 percent of the pages at commercial sites changed every day, against less than 10 percent in the other domains (2000a, §2.3 and §3.1, Figure 2). The crawl itself was polite: it ran only at night and waited at least 10 seconds between requests to the same site (§2.3). Fetterly, Manasse, Najork, and Wiener (2003, §1 and §5) fetched 151 million HTML pages once a week for eleven weeks. They report that pages that change "usually change only in their markup or in trivial ways", and that "past changes to a page are a good predictor of future changes" (§5).

A model of change lets a crawler compare policies before it runs them. The model used on this page is the **Poisson process**: changes to a page arrive independently, at random times, at an average rate $\lambda$ that differs from page to page. A page with $\lambda = 2$ per day changes twice a day on average, and on a given day it may still change zero, one, three or more times. [[poisson-distribution|The Poisson Distribution]] treats the process in full; one fact is needed here. The waiting time $T$ from any moment until the next change has the exponential distribution, with density $\lambda e^{-\lambda t}$. So the probability that a page has not changed in the $t$ days since it was fetched is

$$P[T > t] = \int_t^\infty \lambda e^{-\lambda s}\, ds = e^{-\lambda t}.$$

The model is memoryless: how long ago the page last changed says nothing about when it will change next. That property makes the calculations below short.

Cho and Garcia-Molina tested the model on their daily crawl. For the pages whose average interval between changes was 20 days, the intervals followed the exponential distribution closely, and they report similar results for other average intervals "when we had sufficient data" (2000a, §3.4, Figure 6). They name the limits of the test themselves. Daily visits could not check the model for pages that change more than once a day, and four months could not check it for pages that never changed during the study. Pages updated at regular intervals need not follow a Poisson process at all. Their argument for using the model anyway is that a crawler managing hundreds of millions of pages cannot easily pick out the regular ones, so the collection as a whole "may be considered to change by a random process on average" (§3.4).

A later test aimed at the fast pages that the daily crawl could not resolve. Grimes and O'Brien (2008, §2) took 29,000 URLs from Google's crawl that changed on average more often than every 48 hours and fetched them every hour, counting a change when a page's simhash differed by 6 or more bits; they analyzed the 80 percent of these URLs with at least 500 consecutive successful fetches. Many pages whose average interval was about a day changed at exactly 24 hours, the volume of changes followed local time of day and fell at weekends, and nearly 20 percent of the pages were more consistent with an hourly schedule than with a Poisson process (§3 and §4). They call the case for the Poisson model on these pages "somewhat inconclusive": "relatively few pages in our sample were strictly consistent with a Poisson model, but only a small portion differ significantly" (§4).

A page regenerated on a fixed schedule, such as a bulletin rewritten every morning, therefore breaks the model: what happened yesterday says a great deal about today. Every result below is a statement about pages whose changes are well described by a Poisson process.

## Freshness and age of a copy

With random changes, a crawler can control only how current its collection is on average. Cho and Garcia-Molina (2000b, §2.1) define two measures:

- **Freshness** is the fraction of the collection's pages whose copies are up to date, that is, identical to the live page.
- **Age** is how long a page's copy has been out of date, averaged over the collection. A current copy has age zero.

Freshness counts how many copies are stale. Age also counts how stale they are. Both change over time, so a crawler is judged by their averages over a long period.

### Freshness of one page

A copy stays fresh from a visit until the page's first change, so its chance of being fresh decays like the chance of no change, and the long-run freshness is that decay averaged between visits.

**The formal version.** Follow one page, with change rate $\lambda$, that the crawler revisits every $I$ days, so its visit frequency is $f = 1/I$. Just after a visit, at time $0$, the copy is certainly fresh. At time $t$ before the next visit, it is fresh only if the page has not changed since time $0$, which has probability $e^{-\lambda t}$. Write $F(t)$ for the freshness of the copy at time $t$, which is 1 or 0. Its expected value is

$$E[F(t)] = 1 \cdot e^{-\lambda t} + 0 \cdot \left(1 - e^{-\lambda t}\right) = e^{-\lambda t}.$$

The next visit resets the copy, so the same pattern repeats in every interval. The long-run average freshness is the average of $e^{-\lambda t}$ over one interval:

$$\bar{F} = \frac{1}{I} \int_0^I e^{-\lambda t}\, dt = \frac{1}{I} \left[ -\frac{e^{-\lambda t}}{\lambda} \right]_0^I = \frac{1 - e^{-\lambda I}}{\lambda I}.$$

Only the product $\lambda I$ appears. Write $r = \lambda I = \lambda / f$ for the expected number of changes between visits. Then

$$\bar{F}(r) = \frac{1 - e^{-r}}{r}.$$

In words: the average freshness of a copy depends only on how many changes are expected between visits, not on the change rate or the visit rate separately.

**Example (visited as often as it changes).** A page that changes once a day on average, $\lambda = 1$, and is visited daily, $I = 1$, has a fresh copy 63.2 percent of the time: $\bar{F}(1) = 1 - e^{-1} = 0.632$. The probability that the copy is fresh falls from 1 just after the visit to $e^{-0.5} = 0.607$ at noon and $e^{-1} = 0.368$ just before the next visit. Although the crawler visits exactly as often as the page changes, the copy is stale more than a third of the time, because changes come at random moments: some days bring two changes and others none, and a visit can undo only the changes before it.

### Age of one page

The age of a copy needs one more step than its freshness: averaging how long the copy has been wrong over the possible times of the page's first change. If the page first changes at time $s$ after the visit, then at a later time $t$ the copy has been stale for $t - s$. Weight each possible first-change time $s$ by its density $\lambda e^{-\lambda s}$:

$$E[A(t)] = \int_0^t (t - s)\, \lambda e^{-\lambda s}\, ds = t - \frac{1 - e^{-\lambda t}}{\lambda}.$$

The integral splits into two. The first part is $t \int_0^t \lambda e^{-\lambda s}\, ds = t(1 - e^{-\lambda t})$. The second, by parts with $u = s$ and $dv = \lambda e^{-\lambda s}\, ds$, is

$$\int_0^t s\, \lambda e^{-\lambda s}\, ds = \Big[ -s\, e^{-\lambda s} \Big]_0^t + \int_0^t e^{-\lambda s}\, ds = -t e^{-\lambda t} + \frac{1 - e^{-\lambda t}}{\lambda}.$$

Subtracting, the terms $t e^{-\lambda t}$ cancel and $t - (1 - e^{-\lambda t})/\lambda$ remains. If the page has not changed by time $t$ the age is zero, so that case adds nothing.

Averaging over the interval as for freshness, term by term:

$$\frac{1}{I}\int_0^I t\, dt = \frac{I}{2}, \qquad \frac{1}{I}\int_0^I \frac{1}{\lambda}\, dt = \frac{1}{\lambda}, \qquad \frac{1}{I}\int_0^I \frac{e^{-\lambda t}}{\lambda}\, dt = \frac{1 - e^{-\lambda I}}{\lambda^2 I}.$$

The average age is the first minus the second plus the third. Writing $r = \lambda I$, so that $1/\lambda = I/r$ and $1/(\lambda^2 I) = I/r^2$,

$$\bar{A} = \frac{I}{2} - \frac{1}{\lambda} + \frac{1 - e^{-\lambda I}}{\lambda^2 I} = I \left( \frac{1}{2} - \frac{1}{r} + \frac{1 - e^{-r}}{r^2} \right).$$

Unlike freshness, age depends on the interval $I$ as well as on $r$: it is measured in days, and a longer interval leaves more time to be stale. For the page that changes once a day and is visited daily, $I = 1$ and $r = 1$ give $\bar{A} = \tfrac{1}{2} - 1 + (1 - e^{-1}) = 0.5 - 1 + 0.632 = 0.132$ days, about 3.2 hours. Expected age rises slowly at first, since the page probably has not changed yet, and then grows almost linearly.

{{figure: freshness-age-over-time.svg | Expected freshness and age of one page that changes once a day on average and is visited every day. Notice that each visit resets both curves, that freshness falls fastest just after a visit, and that expected age starts flat before growing almost linearly. Over a day, freshness averages 0.632 and age 0.132 days.}}

The script checks both formulas against a simulation of Poisson changes, 30 runs of 2,000 simulated days each. For the daily case, the median average freshness was 0.6319, with the middle half of the runs between 0.6263 and 0.6351, against the formula's 0.6321. The median average age was 0.1324 days, against 0.1321.

### How often to visit one page

The freshness formula says directly what each extra visit buys. For the page that changes once a day:

| Visits per day | $r = \lambda / f$ | Average freshness | Average age |
|---|---|---|---|
| 0.5 | 2 | 0.432 | 10.4 hours |
| 1 | 1 | 0.632 | 3.2 hours |
| 2 | 0.5 | 0.787 | 0.9 hours |
| 4 | 0.25 | 0.885 | 0.2 hours |
| 10 | 0.1 | 0.952 | 0.04 hours |

Doubling the visit rate from one to two a day raises freshness by 0.155, and doubling it again adds only 0.098: each extra visit buys less than the one before. Average freshness of 0.8 requires $r \le 0.464$, about 2.15 visits for every change. Values are rounded to three places, and ages to a tenth of an hour except the last.

{{figure: freshness-vs-r.svg | Average freshness of a page as a function of r, the expected number of changes between visits. Notice how slowly the curve approaches 1 as r falls: at one change per visit the copy is fresh 63.2 percent of the time, and keeping it fresh 80 percent of the time needs r of at most 0.464, a little more than two visits per change.}}

## Why visiting in proportion to change loses

A crawler has a fixed budget of fetches per day, and the intuitive policy spends it in proportion to change: a page changing ten times as often is visited ten times as often. Cho and Garcia-Molina (2000b, §5) call this the **proportional** policy and compare it with the **uniform** policy, which visits every page equally often. Under freshness, the proportional policy never wins.

### Two pages

Two pages, one changing 9 times a day and the other once a day, with 10 visits a day in total, are the example Cho and Garcia-Molina (2000b, §5.2) use to show why.

**Example (five and five against nine and one).** Giving 5 visits to each page yields a higher mean freshness than giving 9 to the fast page and 1 to the slow one, by 0.685 to 0.632. The table also shows the best split, found by search on a grid of 0.01 visits:

| Policy | Visits per day | Freshness of fast page | Freshness of slow page | Mean freshness |
|---|---|---|---|---|
| Uniform | 5 and 5 | 0.464 | 0.906 | 0.685 |
| Proportional | 9 and 1 | 0.632 | 0.632 | 0.632 |
| Best split | 6.89 and 3.11 | 0.558 | 0.855 | 0.707 |

The proportional policy gives each page the same $r = 1$, and so the same freshness as the page visited as often as it changes, 0.632. It spends 9 visits keeping the fast page fresh 63 percent of the time. Moving four of those visits to the slow page costs the fast page some freshness, but it raises the slow page from 63 to 91 percent. A visit to a page that changes very often buys little, because its copy goes stale again almost at once. The best allocation still gives the fast page more visits than the slow one, but far fewer than in proportion to its change rate. Cho and Garcia-Molina's own plot of this case puts the best share of visits for the slow page near 0.3 (2000b, §5.2, Figure 9(e)), consistent with the script's 3.11 of 10.

{{figure: two-page-allocation.svg | Mean freshness of the two pages for every way of dividing 10 visits a day between them. Notice that the curve peaks at 6.89 visits to the fast page, that the uniform split sits close to the peak, and that the proportional split, 9 visits to the fast page, lies on the steep part of the curve, well below it.}}

Cho and Garcia-Molina (2000a, §4.3) give a cruder version of the same effect, with one visit a day to share between a page that changes every day and one that changes every second: a visit to the slow page keeps it current for about half a day, a visit to the fast one for about half a second.

### Uniform beats proportional for any set of rates

The two-page result holds for every collection, not only for the rates chosen. Cho and Garcia-Molina (2000b, Appendix D, Theorem 3) prove that uniform visits give at least the mean freshness of proportional visits, for any change rates and any budget. The proof rests on one property of the freshness curve: it is convex.

**The formal version.** Write $g(r) = (1 - e^{-r})/r$ for the average freshness of a page with $r$ expected changes between visits. Take $N$ pages with change rates $\lambda_1, \ldots, \lambda_N$, whose mean is $\bar\lambda$, and a budget that allows $f$ visits per page on average. Under proportional visits, page $i$ gets $f\lambda_i/\bar\lambda$ visits, so every page has the same $r = \bar\lambda/f$, and the mean freshness is $g(\bar\lambda/f)$. Under uniform visits, page $i$ gets $f$ visits, so its $r_i$ is $\lambda_i/f$, and the mean freshness is the average of the $g(\lambda_i/f)$. The average of the $\lambda_i/f$ is $\bar\lambda/f$. For a convex function, the average of its values is at least its value at the average point (Jensen's inequality, which the paper proves by induction as its Lemma 3). So

$$\frac{1}{N}\sum_{i=1}^{N} g\!\left(\frac{\lambda_i}{f}\right) \;\ge\; g\!\left(\frac{\bar\lambda}{f}\right),$$

with the uniform policy on the left and the proportional policy on the right. The paper notes that the convexity can be checked by differentiating twice. A shorter route, the site's own, uses the derivation of freshness: substituting $s = t/I$ in the integral that defined $\bar F$ gives $g(r) = \int_0^1 e^{-rs}\, ds$, and differentiating twice under the integral gives $g''(r) = \int_0^1 s^2 e^{-rs}\, ds > 0$. The inequality is therefore strict unless all the rates are equal.

On the two pages, $\bar\lambda = 5$ and $f = 5$. The proportional policy gives both pages $g(1) = 0.632$. The uniform policy gives the fast page $g(1.8) = 0.464$ and the slow page $g(0.2) = 0.906$, which average 0.685. In words: the proportional policy puts every page at the same point of the freshness curve, and the uniform policy spreads the pages along it. Because the curve falls steeply at small $r$ and flattens at large $r$, the slow pages gain more than the fast pages lose. Cho and Garcia-Molina prove the same ordering for age, from the concavity of age in the change rate (2000b, Appendix D, Theorem 4).

How much the choice matters on a realistic collection, Cho and Garcia-Molina estimate rather than measure. For 100 million pages and a budget of one visit per page a month on average, with change rates set from the distribution they measured (23 percent of pages changing daily, 15 percent weekly and so on, and pages that never changed assumed to change once a year), they predict a mean freshness of 0.12 under the proportional policy, 0.57 under the uniform one and 0.62 under the optimal one, and ages of 400, 5.6 and 4.3 days (2000b, §6.3, Table 6). They call the assumptions "a crude approximation".

## The best division of visits

The best split of the two pages was found by search, and it can be found without searching. A move of one visit from one page to another helps whenever the receiving page gains more freshness than the giving page loses, so at the best split one more visit is worth the same on every page that is visited.

### The marginal value of a visit

**The formal version.** Write the average freshness of a page as a function of its visit frequency,

$$\bar{F}(\lambda, f) = \frac{f}{\lambda}\left(1 - e^{-\lambda / f}\right).$$

Differentiate with respect to $f$ by the product rule. The derivative of $f/\lambda$ is $1/\lambda$. The derivative of $1 - e^{-\lambda/f}$ is $-e^{-\lambda/f}$ times the derivative of $-\lambda/f$, which is $\lambda/f^2$, so it equals $-(\lambda/f^2)\,e^{-\lambda/f}$. Together,

$$\frac{\partial \bar{F}}{\partial f} = \frac{1}{\lambda}\left(1 - e^{-\lambda/f}\right) - \frac{f}{\lambda} \cdot \frac{\lambda}{f^2}\, e^{-\lambda/f} = \frac{1 - e^{-r}}{\lambda} - \frac{e^{-r}}{f}, \qquad r = \frac{\lambda}{f}.$$

This is the freshness gained per additional visit, the **marginal value** of a visit.

For the two pages under the proportional policy, the marginal value is 0.029 for the fast page and 0.264 for the slow one. A visit taken from the fast page loses about 0.029 of its freshness, and the same visit given to the slow page gains about 0.264, so the move is worth making. Under the uniform policy the comparison runs the other way, 0.060 for the fast page against 0.018 for the slow, so a few visits should move back to the fast page. At the optimum the two marginal values are equal, at 0.0417, and no transfer of a visit in either direction helps. That optimum is the 6.89 and 3.11 split the search found.

This is the method of Lagrange multipliers, which Cho and Garcia-Molina (2000b, §5.3) use for the general problem. The aim is to maximize the mean freshness of $N$ pages, $\frac{1}{N}\sum_i \bar{F}(\lambda_i, f_i)$, subject to a fixed total $\sum_i f_i$. The optimal frequencies satisfy

$$\frac{\partial \bar{F}}{\partial f}(\lambda_i, f_i) = \mu \quad \text{for every page that is visited at all,}$$

for one constant $\mu$ chosen so that the frequencies add up to the budget. Two facts make this condition easy to use.

- The second derivative is negative. Differentiating the two terms of the first derivative, with $dr/df = -\lambda/f^2$: the first gives $\frac{e^{-r}}{\lambda} \cdot \left(-\frac{\lambda}{f^2}\right) = -\frac{e^{-r}}{f^2}$, and the second gives $-\frac{e^{-r}}{f} \cdot \frac{\lambda}{f^2} + \frac{e^{-r}}{f^2}$. The terms $\pm e^{-r}/f^2$ cancel, leaving $\frac{\partial^2 \bar{F}}{\partial f^2} = -\frac{\lambda e^{-r}}{f^3} < 0$. So each page's freshness is concave in its visit rate: every extra visit is worth less than the one before. The equal-marginal point is therefore a maximum, not a minimum.
- As $f$ approaches 0, the marginal value approaches $1/\lambda$, because $r = \lambda/f$ grows without bound, $e^{-r}$ falls to zero faster than $1/f$ grows, and the first term tends to $1/\lambda$. When visits are rare, each visit leaves the copy fresh until the next change, which takes $1/\lambda$ days on average, and that is all a visit can buy. A page whose $1/\lambda$ is below $\mu$ is therefore not worth even one visit, and the optimum skips it entirely.

With a small budget the effect is stark. With only one visit a day for the same two pages, the optimum gives it all to the slow page, for a mean freshness of 0.316, against 0.244 for the uniform split and 0.100 for the proportional one. Cho and Garcia-Molina draw the same lesson from this case: "when it is not possible to keep up with everything, it is better to focus on what we can track" (2000b, §5.2).

### Five pages

Cho and Garcia-Molina (2000b, §5.3, Example 4 and Table 5) illustrate the general solution with five pages that change 1, 2, 3, 4 and 5 times a day and a budget of 5 visits a day. Solving the Lagrange condition numerically gives $\mu = 0.2164$.

**Example (the page that gets no visits).** Of the five pages, the one that changes 5 times a day gets no visits at all: a visit to it is worth at most $1/5 = 0.2$, less than $\mu$. Every other page has $1/\lambda \ge 0.25$, above $\mu$. The full solution:

| Change rate (per day) | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Optimal visits per day | 1.15 | 1.36 | 1.35 | 1.14 | 0.00 |
| Proportional visits per day | 0.33 | 0.67 | 1.00 | 1.33 | 1.67 |

The page that changes most often is not visited at all, and the page that changes four times a day gets fewer visits than the one that changes twice. The mean freshness is 0.374 for the optimum, 0.365 for uniform visits and 0.317 for proportional ones. The computed frequencies match the values Cho and Garcia-Molina report in their Table 5. They also show that the curve of optimal visit rate against change rate has the same shape for any collection, scaled by a constant, and conclude: "To improve freshness, we should penalize the elements that change too often" (2000b, §5.3 and Appendix E).

{{figure: optimal-visit-rate.svg | Optimal visits a day as a function of a page's change rate, for the five-page example, with the five pages marked as dots. Notice that the optimal rate rises with the change rate only up to about 2.5 changes a day, then falls, and is zero for pages changing more than about 4.6 times a day. The proportional line does the opposite for fast-changing pages.}}

### When the measure is age, or pages differ in importance

The neglect of fast pages is a property of freshness, and it does not survive every change of measure or of weighting.

- **Freshness.** The policy that maximizes mean freshness visits pages with moderate change rates most, and visits pages that change extremely often less than slower ones, since keeping them fresh is a losing battle.
- **Age.** Minimizing average age instead of maximizing freshness gives more visits to faster-changing pages, because a stale copy of a fast page grows old quickly and age counts how old. The same Lagrange argument applies with the age formula in place of the freshness formula. Differentiating $\bar{A} = \frac{1}{2f} - \frac{1}{\lambda} + \frac{f}{\lambda^2}\left(1 - e^{-\lambda/f}\right)$ gives $\frac{\partial \bar{A}}{\partial f} = -\frac{1}{2f^2} + \frac{1 - e^{-r}}{\lambda^2} - \frac{e^{-r}}{\lambda f}$. Differentiating again, with $dr/df = -\lambda/f^2$: the first term gives $\frac{1}{f^3}$, the second gives $-\frac{e^{-r}}{\lambda f^2}$, and the third gives $-\frac{e^{-r}}{f^3} + \frac{e^{-r}}{\lambda f^2}$. The terms $\pm e^{-r}/(\lambda f^2)$ cancel, leaving $\frac{\partial^2 \bar{A}}{\partial f^2} = \frac{1 - e^{-r}}{f^3} > 0$. So each page's age is convex in its visit rate, and a point where the derivatives are equal is a minimum. As $f$ approaches 0 the derivative falls without bound, because of the term $-1/(2f^2)$, so a first visit always pays and, unlike the freshness optimum, the age optimum visits every page. The mean age is therefore smallest where this derivative is the same for every page. Solving that condition numerically for the five-page example gives 0.83, 0.97, 1.03, 1.07 and 1.09 visits a day for the pages that change 1 to 5 times a day, for a mean age of 6.01 hours against 6.10 hours under uniform visits. The rates stay close to uniform and rise with the change rate, as Cho and Garcia-Molina also observe (2000b, §5.3). They print 0.84, 0.97, 1.03, 1.07 and 1.09 for the same example (Table 5). The script's lowest rate is 0.8349, which rounds to 0.83; their 0.84 differs from it by less than 0.01, and the other four agree.
- **Importance.** A stale copy of a popular page costs more than a stale copy of an obscure one. Manning, Raghavan, and Schütze (2008, §20.2.3) make a page's crawl priority "a function of both its change rate and its quality", because "a large number of spam pages change completely on every fetch". If freshness is weighted, maximizing $\sum_i w_i \bar F(\lambda_i, f_i)$ with a weight $w_i$ for each page's importance, the same Lagrange argument gives $w_i\, \partial \bar F/\partial f = \mu$ for every visited page: a page's marginal value is scaled by its weight, so an important page keeps its visits at a higher change rate than an unimportant one. That extension is the site's derivation, not a result of the papers above.

## Estimating a page's change rate

Every allocation above assumes the crawler knows each page's change rate $\lambda$. It does not, because it sees a page only when it visits. If the page differs from the last visit, it has changed at least once, but the crawler cannot tell how many times. A naive estimate divides the number of visits at which a change was detected by the time observed. It is biased low for pages that change often, since several changes between visits count as one. Fetterly and colleagues' finding that past changes predict future ones (2003, §5) is, on this site's reading, what makes an estimate from a page's history worth having, and the frontier of Manning, Raghavan, and Schütze (2008, §20.2.3) sets a page's priority from "the rate at which the web page at this URL has changed between previous crawls".

The Poisson model supplies the correction. A visit does not count changes; it reports only whether there was at least one, and the model says how often that should happen.

**The formal version.** Suppose the page is visited $n$ times at a fixed interval $I$, and a change is detected at $X$ of the visits. Under the model, an interval contains no change with probability $e^{-\lambda I}$, so each visit detects a change with probability $p = 1 - e^{-\lambda I}$, independently of the others. The number of detections $X$ is then [[binomial-distribution|binomial]] with $n$ trials and success probability $p$, and the value of $p$ that makes the observed count most likely is the observed fraction, $\hat{p} = X/n$ ([[maximum-likelihood-estimation|maximum likelihood estimation]]). Solving $\hat{p} = 1 - e^{-\lambda I}$ for $\lambda$ gives the estimate

$$\hat{\lambda} = -\frac{1}{I} \ln\left(1 - \frac{X}{n}\right).$$

The naive estimate is $X/(nI)$. Since $-\ln(1 - x) = x + x^2/2 + x^3/3 + \cdots$ is larger than $x$ for every $x$ between 0 and 1, the corrected estimate is always the larger of the two. The two agree when detections are rare and differ most when nearly every visit finds a change.

The estimate fails when every visit detects a change: with $X = n$ the logarithm is of zero. Cho and Garcia-Molina (2003b, §4.2) add 0.5 inside the logarithm, $-\frac{1}{I}\ln\left(\frac{n - X + 0.5}{n + 0.5}\right)$, which is finite even when $X = n$. Grimes and O'Brien (2008, §2), who report this form, describe it as reducing the bias of the naive estimate, with "significantly better bias, even for small (N < 50) observations"; they write its reciprocal, the mean time between changes in units of the visit interval. The estimator derived above is the one this page relies on. [[poisson-processes|The Poisson Process]] (Proposition 2) works out how precise it is and which visit interval makes it most precise: about 1.6 expected changes between visits.

The script checks the estimate by simulation. A simulated page changes twice a day on average and is visited daily for 1,000 days, 30 times with different seeds. A daily visit detects a change with probability $1 - e^{-2} = 0.865$. The naive estimate has a median of 0.861 changes a day over the 30 runs, less than half the true rate of 2. The estimate $-\ln(1 - X/n)/I$ has a median of 1.970, with the middle half of the runs between 1.959 and 2.025. With 0.5 added inside the logarithm the median is 1.967, so with 1,000 visits the 0.5 hardly matters.

## Cheaper revisits: validators, sitemaps and notifications

The freshness arithmetic counts visits, and a visit costs less when the server can say that nothing has changed. Three mechanisms let a site tell a crawler so.

- **Conditional requests.** When a server sends a page, it may include an `ETag`, an identifier for that version of the page, and a `Last-Modified` date (Fielding, Nottingham, and Reschke, 2022, §8.8.2 and §8.8.3). On the next visit, the crawler sends them back in `If-None-Match` and `If-Modified-Since` headers (§13.1.2 and §13.1.3). If the page has not changed, the server answers with status 304 (Not Modified) and no content (§15.4.5). The standard names crawling as one use: `If-Modified-Since` serves "to limit the scope of a web traversal to resources that have recently changed" (§13.1.3).
- **Sitemaps.** A site can list its URLs in an XML sitemap, with an optional `<lastmod>` date for each, which "must be set to the date the linked page was last modified, not when the sitemap is generated" (sitemaps.org, 2016). A crawler that reads the sitemap can skip pages whose dates have not moved, and it can find new pages that have no links yet, as [[deep-web|The Deep Web]] describes. The protocol's `<changefreq>` field, by contrast, "is considered a hint and not a command".
- **Notifications.** Some sites announce changes instead of waiting to be checked. A syndication feed in the Atom format lists recent entries with an `updated` time, which marks the last change "the publisher considers significant" (Nottingham and Sayre, 2005, §4.2.15). Under IndexNow, a site sends participating search engines a URL that "has been added, updated, or deleted"; a 200 response "only indicates that the search engine has received your URL" (IndexNow, n.d.).

This site shows two of these at work. In a crawl of a local copy of the site on 21 December 2026, which fetched 900 pages when the site had 895 library pages, the stylesheet came with both validators, and a repeat request that sent them back was answered 304 with no content, instead of its 32,802 bytes. The home page, 4,082 bytes, came with an `ETag` and no `Last-Modified` date, and its repeat was also a 304 with no content. By the site's code (`app/responses.py`, checked at the commit of that crawl), each page's `ETag` is a weak validator computed from the page's body together with the identity of the whole generation of the site being served, so a new publication of any page, or new code, gives every page a new `ETag`: after such a change, a revisit transfers each page again even if its own text is the same. The site's sitemap is finer-grained: each page's `<lastmod>` is the date of the last commit that changed that page's own source file, leaving out commits that only moved pages in the site's structure, computed from the repository's history at each deploy and each publication (`app/crawlers.py`, `app/lastmod.py`, `tools/storage/publish.py`). The two signals answer different questions, whether anything served has changed and whether this page's text has, and a crawler that wants the second should read the sitemap.

A conditional request does not change the freshness arithmetic, since the crawler must still ask. It does make each check of an unchanged page nearly free in bytes, though not in requests, which [[crawler-politeness|politeness]] still limits. Each of these mechanisms depends on the site's cooperation and accuracy. A server that sends a new `Last-Modified` date on every request, or none, gives the crawler no help, and a feed's `updated` time follows the publisher's view of what is significant, which need not be the crawler's. The crawler must then fetch the page and compare the content itself, as [[monitoring-websites|Monitoring Websites]] does.

## Terms used on this page

- **Fresh copy**: a stored copy identical to the live page.
- **Freshness**: the fraction of a collection's copies that are fresh; for one page, the long-run fraction of time its copy is fresh, $\bar F$.
- **Age**: how long a copy has been out of date, zero for a fresh copy; $\bar A$ is its long-run average.
- **Change rate** $\lambda$: the average number of changes to a page per day under the Poisson model.
- **Visit frequency** $f$: visits per day to a page; $I = 1/f$ is the interval between visits.
- **$r = \lambda/f$**: the expected number of changes between visits.
- **Proportional policy**: visits in proportion to each page's change rate, so every page has the same $r$.
- **Uniform policy**: the same number of visits for every page.
- **Marginal value of a visit**: $\partial \bar F/\partial f$, the freshness gained by one more visit per day.
- **Lagrange multiplier** $\mu$: the common marginal value at the optimal division of a fixed budget.
- **Validator**: an `ETag` or `Last-Modified` value that lets a server answer a conditional request with 304 when nothing has changed.

## Worked problems

The problems are the site's own, posed on this page's formulas. The script checks every number in them.

**Problem 1 (freshness and age of one page).** A page changes twice a day on average and is visited every 6 hours. Find its average freshness and average age.

Here $\lambda = 2$ per day and $I = 0.25$ days, so $r = \lambda I = 0.5$ changes are expected between visits. The freshness is

$$\bar{F} = \frac{1 - e^{-0.5}}{0.5} = \frac{1 - 0.6065}{0.5} = 0.787.$$

For the age, $1/r = 2$ and $(1 - e^{-r})/r^2 = 0.3935/0.25 = 1.5739$, so

$$\bar{A} = I\left(\frac{1}{2} - \frac{1}{r} + \frac{1 - e^{-r}}{r^2}\right) = 0.25\,(0.5 - 2 + 1.5739) = 0.25 \times 0.0739 = 0.0185 \text{ days},$$

which is 0.44 hours, about 27 minutes. The copy is fresh 78.7 percent of the time. The freshness is the same as for the page in the table of visit rates that changes once a day and is visited twice a day, since both have $r = 0.5$. The age is half of that page's 0.9 hours, because the interval $I$ multiplies the age formula and is half as long.

**Problem 2 (the visit rate for a target freshness).** How often must a page that changes once a day be visited to be fresh 90 percent of the time?

We need $r$ with $(1 - e^{-r})/r = 0.9$. The equation has no closed-form solution, but it has exactly one root, since $\bar{F}(r)$ falls steadily from 1 as $r$ grows. A first guess comes from the series $e^{-r} = 1 - r + r^2/2 - \cdots$, which gives $\bar{F}(r) \approx 1 - r/2$ for small $r$ and so $r \approx 0.2$. That guess gives $\bar{F}(0.2) = 0.9063$, slightly too fresh, so the root is a little larger. Solving numerically gives $r = 0.215$. The page must be visited $1/r = 4.66$ times for every change, that is 4.66 times a day, or about every 5 hours and 9 minutes. Compare the 2.15 visits per change that 80 percent needed: the last ten points of freshness more than double the cost.

**Problem 3 (three pages, one of them fast).** Three pages change 1, 2 and 10 times a day, and the crawler has 3 visits a day in total. Find the allocation that maximizes mean freshness, and compare it with the uniform and proportional ones.

The Lagrange condition asks for a constant $\mu$ with $\partial\bar{F}/\partial f = \mu$ for every page that is visited, and a page is skipped when its $1/\lambda$ is below $\mu$. The marginal value of a first visit is $1$, $0.5$ and $0.1$ for the three pages. Solving numerically for the $\mu$ at which the visit rates add up to 3 gives $\mu = 0.1706$. That is above $0.1$, so the page that changes 10 times a day is skipped, and the other two share the budget:

| Change rate (per day) | 1 | 2 | 10 | Mean freshness |
|---|---|---|---|---|
| Optimal visits | 1.348 | 1.652 | 0 | |
| Freshness under the optimum | 0.706 | 0.580 | 0 | 0.429 |
| Freshness under uniform visits (1 each) | 0.632 | 0.432 | 0.100 | 0.388 |
| Proportional visits | 0.231 | 0.462 | 2.308 | |
| Freshness under proportional visits | 0.228 | 0.228 | 0.228 | 0.228 |

As a check on the optimum, the marginal value $\partial\bar{F}/\partial f$ is $0.1706$ at both visited pages. Under uniform visits the fast page's copy is fresh a tenth of the time, which costs a third of the budget. The optimum gives up that tenth and gains more on the other two pages. The proportional policy gives every page $r = 13/3$ and the same freshness, $(1 - e^{-13/3})/(13/3) = 0.228$. It spends 2.3 of the 3 visits on the page that cannot be kept fresh, and it is the worst of the three by a wide margin; the convexity argument guarantees only that it is no better than uniform.

**Problem 4 (estimating a change rate).** A page is visited once a day for 30 days, and a change is detected on 12 of the visits. Estimate its change rate.

The naive estimate is $X/(nI) = 12/30 = 0.4$ changes a day. The estimate from the Poisson model is

$$\hat{\lambda} = -\ln\left(1 - \frac{12}{30}\right) = -\ln 0.6 = 0.511 \text{ changes a day},$$

about 28 percent higher, because some of the 12 days with a change had more than one. With 0.5 added inside the logarithm, as in Cho and Garcia-Molina's form, the estimate is $-\ln(18.5/30.5) = 0.500$. The two corrected values are close because $X$ is far from $n$. They would differ sharply for a page that changed on 29 or 30 of the 30 days.

## A visit buys freshness only until the next change

Under the Poisson model, a visit keeps a copy fresh only until the page next changes, which takes $1/\lambda$ days on average, and that bounds what any visit can buy. It is why a page visited exactly as often as it changes is fresh only 63.2 percent of the time; why visiting in proportion to change rates is never fresher than visiting equally, since freshness is convex in the number of changes between visits; and why the best division equalizes the marginal value of a visit and drops pages whose $1/\lambda$ is below that value. The conclusion belongs to freshness: when the measure is age, fast pages get more visits than slow ones, and when pages carry different importance, an important fast page can keep visits that an unimportant one would lose. A crawler also cannot see $\lambda$, only whether each visit found a change, and $-\ln(1 - X/n)/I$ recovers the rate from that record.

[[poisson-processes|The Poisson Process]] proves how precise that estimate is and finds the visit interval that makes it most precise. [[monitoring-websites|Monitoring Websites]] applies the same arithmetic to a small program that watches a few pages, and recovers a page's true change rate from its check history. [[caching-in-search-engines|Caching in Search Engines]] shows that the share of stale answers served from a cache is one minus the same freshness formula, with the time to live in place of the visit interval. [[deep-web|The Deep Web]] turns from the pages a crawler already knows to those no link leads to.

## References

- Cho, J., and Garcia-Molina, H. (2000a). The evolution of the web and implications for an incremental crawler. In *Proceedings of VLDB 2000*, 200–209.
- Cho, J., and Garcia-Molina, H. (2000b). Synchronizing a database to improve freshness. In *Proceedings of ACM SIGMOD 2000*, 117–128. Stanford technical report version of 25 October 1999; section, table, figure and appendix numbers and quotations follow it.
- Cho, J., and Garcia-Molina, H. (2003b). Estimating frequency of change. *ACM Transactions on Internet Technology*, 3(3), 256–290. Cited from Grimes and O'Brien (2008).
- Fetterly, D., Manasse, M., Najork, M., and Wiener, J. L. (2003). A large-scale study of the evolution of web pages. In *Proceedings of WWW 2003*, 669–678.
- Fielding, R., Nottingham, M., and Reschke, J. (2022). *HTTP Semantics*. RFC 9110, Internet Engineering Task Force.
- Grimes, C., and O'Brien, S. (2008). Microscale evolution of web pages. In *Proceedings of WWW 2008* (poster), 1149–1150.
- IndexNow (n.d.). *Documentation*. https://www.indexnow.org/documentation. Accessed 21 December 2026.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 20.1.2 and 20.2.3. Cambridge University Press. Quotations and section numbers follow the free online edition (2009).
- Nottingham, M., and Sayre, R. (2005). *The Atom Syndication Format*. RFC 4287, Internet Engineering Task Force.
- sitemaps.org (2016). *Sitemaps XML format*. https://www.sitemaps.org/protocol.html. Last updated 21 November 2016; accessed 21 December 2026.
