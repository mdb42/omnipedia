---
title: The Poisson Distribution
summary: The distribution of counts of rare events. The Poisson probability derived as the limit of the binomial, with its mean and variance both equal to lambda; sums of independent Poisson counts; the Poisson process, its time scaling and exponential waiting times; Bortkiewicz's horse-kick deaths in the Prussian army; and overdispersion, tested with Fisher's index of dispersion on weekly deaths from NCHS, where cancer deaths fit the Poisson and all-cause deaths, with their winter peaks, do not. Worked problems on the Poisson approximation, the horse-kick table, a process at 2 events per hour and California's weekly deaths.
tags: statistics, biostatistics, probability, Poisson distribution, rare events, Poisson process, exponential distribution, overdispersion, index of dispersion, negative binomial, mortality, vital statistics
topic: theoretical-probability-distributions
---

From 1875 to 1894 the Prussian army recorded, for each of its army corps and each year, the number of soldiers killed by the kick of a horse. In 1898 Ladislaus von Bortkiewicz tabulated the counts for the 200 corps-years of ten comparable corps: 109 years with no such death, 65 with one, 22 with two, 3 with three and 1 with four. Nobody recorded how many men were at risk or how likely each was to be kicked. Can the pattern of counts be predicted from their average alone?

It can. These are counts of a rare event, in a population of thousands of men each with a tiny chance of the accident in a given year. Bortkiewicz showed that they follow the distribution that Siméon-Denis Poisson had published in 1837 for events with a very small chance in a very large number of trials (Bortkiewicz, 1898, §12; O'Connor and Robertson, 2002). Fisher reprinted the table in *Statistical Methods for Research Workers* as his first example of the Poisson series (Fisher, 1925; 2nd ed. 1928, §15), and it has remained a standard textbook example.

Counts like these are everywhere in public health: deaths in a county in a year, cases of a disease in a week, admissions to an emergency department in an hour. The [[rates-and-standardization|Rates and Standardization]] unit modeled the numerator of every rate as a Poisson count and built its confidence intervals on that model. This article supplies the model. It assumes [[binomial-distribution|The Binomial Distribution]] and the rules for expected values and variances of [[random-variables-expectation-and-variance|Random Variables, Expectation and Variance]].

First we derive the **Poisson distribution** as the limit of the binomial, and prove its central property: the variance equals the mean. Then we describe the Poisson process, which produces the same distribution for events in time. Next we test the model on the horse kicks. Finally we test it on weekly death counts, where the result cuts both ways. Weekly cancer deaths in Iowa fit the Poisson almost exactly, while weekly deaths from all causes vary nearly four times as much as the model allows, and the reason is visible in the data.

## From the binomial to the Poisson

Consider a population of $n$ people, each of whom independently has a small probability $p$ of the event in the period of interest. The number of events is $\text{Bin}(n, p)$, with mean $\lambda = np$. When $n$ is in the thousands, the binomial probabilities are awkward to compute by hand. Worse, $n$ and $p$ are often not even known separately: the army's records gave the number of deaths per corps, not the number of men at risk or the risk per man. What is known is the average count $\lambda$.

Here is the plan. Hold $\lambda$ fixed and let $n$ grow, with $p = \lambda/n$. If the binomial probabilities settle down to a limit that depends only on $\lambda$, that limit is the distribution we want.

Write the binomial probability as a product of four factors:

$$\binom{n}{k}\left(\frac{\lambda}{n}\right)^{k}\left(1 - \frac{\lambda}{n}\right)^{n-k} = \frac{\lambda^k}{k!} \cdot \frac{n(n-1)\cdots(n-k+1)}{n^k} \cdot \left(1 - \frac{\lambda}{n}\right)^{n} \cdot \left(1 - \frac{\lambda}{n}\right)^{-k}.$$

Take a fixed $k$ and follow each factor as $n$ grows:

- The first factor does not depend on $n$.
- The second is $\frac{n}{n} \cdot \frac{n-1}{n} \cdots \frac{n-k+1}{n}$, a product of $k$ terms each tending to 1.
- The third tends to $e^{-\lambda}$, by the limit $(1 + x/n)^n \to e^x$ that defines the exponential function, with $x = -\lambda$.
- The fourth tends to $1^{-k} = 1$, since $1 - \lambda/n \to 1$ and $k$ is fixed.

The limit of a product of finitely many factors is the product of their limits.

So

$$\lim_{n \to \infty} \binom{n}{k}\left(\frac{\lambda}{n}\right)^{k}\left(1 - \frac{\lambda}{n}\right)^{n-k} = \frac{e^{-\lambda}\lambda^k}{k!}, \qquad k = 0, 1, 2, \ldots$$

A random variable with these probabilities has the **Poisson distribution** with mean $\lambda$, written $X \sim \text{Poisson}(\lambda)$ (NIST/SEMATECH, §1.3.6.6.19; Grinstead and Snell, 1997, §5.1). Unlike the binomial, it has no upper limit: any count $0, 1, 2, \ldots$ is possible. The probabilities add to 1 by the power series of the exponential:

$$\sum_{k=0}^{\infty} \frac{e^{-\lambda}\lambda^k}{k!} = e^{-\lambda} \sum_{k=0}^{\infty} \frac{\lambda^k}{k!} = e^{-\lambda} e^{\lambda} = 1.$$

The parameter $\lambda$ is the expected number of events *in the period counted*. If deaths occur at 0.7 per corps per year, the count in one corps-year has $\lambda = 0.7$, and the count in one corps over ten years has $\lambda = 7$. A rate becomes a Poisson mean only once the size of the population and the length of the period are fixed.

**Example (a common misstatement).** "$\lambda$ is the rate of events." The precise statement is that $\lambda$ is the expected count for the particular interval, or population and period, being counted: a rate per unit time multiplied by the length of the interval. The same rate of 0.7 deaths per corps per year gives $\text{Poisson}(0.7)$ for one corps-year and $\text{Poisson}(7)$ for ten, two different distributions.

### How fast the limit arrives

The limit is useful already for small $n$, provided $p$ is small, as the figure and the table show.

{{figure: binomial-to-poisson.svg | Probabilities of k events for a binomial with n = 5 and p = 0.14, a binomial with n = 20 and p = 0.035, and the Poisson distribution with the same mean 0.7. Notice that already at n = 20 the binomial and the Poisson bars are hard to tell apart.}}

The script compared $\text{Bin}(n, 0.7/n)$ with $\text{Poisson}(0.7)$ for several $n$. As a single measure of the difference it used the **total variation distance**: half the sum of the absolute differences between the two sets of probabilities, $\tfrac12\sum_k \lvert p_k - q_k\rvert$. It equals the largest difference between the probabilities the two distributions give to any one event. To see why, let $A$ be any set of counts. Then $P(A) - Q(A) = \sum_{k \in A}(p_k - q_k)$, which is largest when $A$ holds exactly the counts with $p_k > q_k$, and is then the sum $S_+$ of the positive differences. In the other direction, $Q(A) - P(A)$ is at most the sum $S_-$ of the differences $q_k - p_k$ that are positive. Both sets of probabilities add to 1, so $\sum_k (p_k - q_k) = S_+ - S_- = 0$. Hence $S_+ = S_-$, and each is half of $\sum_k \lvert p_k - q_k\rvert = S_+ + S_-$.

| $n$ | $p$ | $P(0)$ | $P(1)$ | $P(2)$ | $P(3)$ | Total variation |
|---|---|---|---|---|---|---|
| 5 | 0.1400 | 0.4704 | 0.3829 | 0.1247 | 0.0203 | 0.0383 |
| 20 | 0.0350 | 0.4904 | 0.3557 | 0.1226 | 0.0267 | 0.0090 |
| 100 | 0.0070 | 0.4954 | 0.3492 | 0.1219 | 0.0281 | 0.0018 |
| 1,000 | 0.0007 | 0.4965 | 0.3478 | 0.1217 | 0.0284 | 0.0002 |
| Poisson | | 0.4966 | 0.3476 | 0.1217 | 0.0284 | |

The distance falls roughly in proportion to $p$; in this table it is between 72% and 79% of $np^2/2$ in every row. That is an observation about these four rows. The general fact is a theorem of Le Cam (1960, Theorem 1 and Proposition 1, pp. 1183–1184), cited here and not proved. Le Cam treats independent trials with any probabilities $p_i$ and bounds the sum of the absolute differences by $2\sum p_i^2$, so the total variation distance as defined here is at most $\sum p_i^2$. For $\text{Bin}(n, p)$ against $\text{Poisson}(np)$ that is $np^2$, which is $\lambda p$. So what matters for the approximation is that $p$ be small, not that $n$ be huge. A count of events among 20 people, each with a 3.5% chance, is already close to Poisson. This is the regime where the normal approximation to the binomial does worst, as [[normal-approximation-to-the-binomial|The Normal Approximation to the Binomial]] shows, and the Poisson takes over.

## Mean and variance

The mean of a Poisson count is $\lambda$, and so is its variance. The proof uses the same device as the binomial's second proof: cancel a factor of $k$ against $k!$ and recognize what is left as a sum of Poisson probabilities.

$$E[X] = \sum_{k=1}^{\infty} k\,\frac{e^{-\lambda}\lambda^k}{k!} = \lambda \sum_{k=1}^{\infty} \frac{e^{-\lambda}\lambda^{k-1}}{(k-1)!} = \lambda,$$

since the last sum, with $j = k - 1$, is the sum of all the Poisson probabilities, which is 1. Next, cancel $k(k - 1)$ against $k!$, which leaves $(k - 2)!$:

$$E[X(X - 1)] = \sum_{k=2}^{\infty} k(k-1)\,\frac{e^{-\lambda}\lambda^k}{k!} = \lambda^2 \sum_{k=2}^{\infty} \frac{e^{-\lambda}\lambda^{k-2}}{(k-2)!} = \lambda^2,$$

where the last sum, with $j = k - 2$, is again the sum of all the Poisson probabilities. Since $X^2 = X(X - 1) + X$,

$$\operatorname{Var}(X) = E[X(X-1)] + E[X] - (E[X])^2 = \lambda^2 + \lambda - \lambda^2 = \lambda. \qquad \square$$

The result agrees with the binomial it came from, whose variance $np(1 - p) = \lambda(1 - \lambda/n)$ tends to $\lambda$ as $n$ grows.

**Example (the spread of a Poisson count).** A Poisson count with mean 100 typically falls about 10 from its mean, and one with mean 10,000 about 100, because the standard deviation is $\sqrt{\lambda}$. The relative spread, $1/\sqrt{\lambda}$, shrinks from 10% to 1%. That is why a rate based on many events is more precise than one based on few, whatever the size of the population. [[rates-in-public-health|Rates in Public Health]] turns this into the relative standard error $1/\sqrt{D}$ for $D$ deaths.

Equality of mean and variance is the property that makes the Poisson model testable. Three kinds of count differ here:

- A binomial count has variance less than its mean, by the factor $1 - p$.
- A Poisson count has variance equal to its mean.
- Counts from a population whose rate varies have variance greater than their mean, as the section "Why a varying rate inflates the variance" proves.

Comparing the variance of observed counts with their mean is therefore the first test of the model.

The distribution is skewed to the right, with skewness $1/\sqrt{\lambda}$ (NIST/SEMATECH, §1.3.6.6.19). The proof repeats the cancellation once more. Canceling $k(k-1)(k-2)$ against $k!$ leaves $(k - 3)!$, so

$$E[X(X-1)(X-2)] = \sum_{k=3}^{\infty} k(k-1)(k-2)\,\frac{e^{-\lambda}\lambda^k}{k!} = \lambda^3 \sum_{k=3}^{\infty} \frac{e^{-\lambda}\lambda^{k-3}}{(k-3)!} = \lambda^3.$$

Since $X^3 = X(X-1)(X-2) + 3X(X-1) + X$, this gives $E[X^3] = \lambda^3 + 3\lambda^2 + \lambda$, and $E[X^2] = \lambda^2 + \lambda$ from above. The third central moment is then

$$E\big[(X - \lambda)^3\big] = E[X^3] - 3\lambda E[X^2] + 3\lambda^2 E[X] - \lambda^3 = (\lambda^3 + 3\lambda^2 + \lambda) - 3\lambda(\lambda^2 + \lambda) + 3\lambda^3 - \lambda^3 = \lambda,$$

and dividing by $\sigma^3 = \lambda^{3/2}$ gives the skewness $1/\sqrt{\lambda}$. $\square$ The skewness is 1.195 for $\lambda = 0.7$, 0.5 for $\lambda = 4$, and 0.090 for $\lambda = 122.67$, each confirmed by summing the series in the script.

The most likely value comes from the ratio of successive probabilities, $P(X = k + 1)/P(X = k) = \lambda/(k + 1)$. The ratio exceeds 1 exactly when $k < \lambda - 1$, so the probabilities rise up to the largest whole number not above $\lambda$ and fall after it. When $\lambda$ is not a whole number, that value is the single most likely one. When $\lambda$ is a whole number, the ratio is exactly 1 at $k = \lambda - 1$, so $\lambda - 1$ and $\lambda$ tie, as $P(X = 3) = P(X = 4) = 0.1954$ do for $\lambda = 4$.

### Sums of independent Poisson counts

Does a sum of Poisson counts stay Poisson? If $X \sim \text{Poisson}(\lambda)$ and $Y \sim \text{Poisson}(\mu)$ are independent, then $X + Y \sim \text{Poisson}(\lambda + \mu)$. The event $X + Y = n$ splits into the disjoint events $X = k, Y = n - k$ for $k = 0, \ldots, n$, so

$$P(X + Y = n) = \sum_{k=0}^{n} \frac{e^{-\lambda}\lambda^k}{k!}\cdot\frac{e^{-\mu}\mu^{n-k}}{(n-k)!} = \frac{e^{-(\lambda+\mu)}}{n!}\sum_{k=0}^{n}\binom{n}{k}\lambda^k\mu^{n-k} = \frac{e^{-(\lambda+\mu)}(\lambda+\mu)^n}{n!},$$

by the binomial theorem. $\square$

So deaths can be added across days, counties or age groups and remain Poisson, as long as the parts are independent. This is also what makes the indirect standardization of [[direct-and-indirect-standardization|Direct and Indirect Standardization]] work. The observed deaths in a study population, summed over age groups, form a single Poisson count to compare with its expected value.

The result extends to any number of independent Poisson counts by adding them one at a time. Three counts are independent when $P(X_1 = a, X_2 = b, X_3 = c)$ is the product of the three separate probabilities for all values, and likewise for more. The sum of the first two is then independent of the third:

$$P(X_1 + X_2 = m,\ X_3 = c) = \sum_{k=0}^{m} P(X_1 = k)\,P(X_2 = m - k)\,P(X_3 = c) = P(X_1 + X_2 = m)\,P(X_3 = c).$$

So $X_1 + X_2$ is a Poisson count independent of $X_3$, the two-count result applies again, and by induction the sum of any number of independent Poisson counts is Poisson with the sum of their means.

**Example (one corps over ten years).** If one corps's yearly counts are independent Poisson counts with the mean of the ten comparable corps, 0.61 deaths a year, its total over ten years is a $\text{Poisson}(6.1)$ count, with standard deviation $\sqrt{6.1} = 2.470$. A decade with no such death has probability $e^{-6.1} = 0.0022$.

## The Poisson process

The binomial limit explains the Poisson distribution for a fixed population. What about events in time, such as arrivals at an emergency department, where there is no population of trials to count? A second derivation covers them. Suppose events occur at random times, and that:

1. the numbers of events in non-overlapping time intervals are independent;
2. the rate is constant: in a short interval of length $h$, the probability of an event is approximately $\lambda h$, the same at every time;
3. events do not coincide: the probability of two or more events in a short interval is negligible compared with the probability of one.

The idea is to turn time into trials. Divide an interval of length $t$ into $n$ equal pieces. By the third assumption each piece holds at most one event. By the second, it holds one with probability about $\lambda t/n$. By the first, the pieces are independent. The number of events is then approximately $\text{Bin}(n, \lambda t/n)$. Letting $n$ grow gives the limit derived above, with mean $\lambda t$:

$$P\big(N(t) = k\big) = \frac{e^{-\lambda t}(\lambda t)^k}{k!}.$$

That argument is the idea, not a proof, because it treats the approximations in the second and third assumptions as exact.

**The formal version.** Write $N(t)$ for the number of events in $[0, t]$ and $P_k(t) = P(N(t) = k)$. State the second and third assumptions precisely: in any interval of length $h$, the probability of exactly one event is $\lambda h + o(h)$ and the probability of two or more is $o(h)$, where $o(h)$ stands for any quantity whose ratio to $h$ tends to 0 as $h \to 0$. The probability of no event in the interval is then $1 - \lambda h + o(h)$.

*No events.* There is no event in $[0, t + h]$ exactly when there is none in $[0, t]$ and none in $(t, t + h]$. The two intervals do not overlap, so by the first assumption

$$P_0(t + h) = P_0(t)\,\big(1 - \lambda h + o(h)\big), \qquad \text{so} \qquad \frac{P_0(t + h) - P_0(t)}{h} = -\lambda P_0(t) + \frac{o(h)}{h}.$$

Letting $h \to 0$ gives $P_0'(t) = -\lambda P_0(t)$, as a derivative from the right; the derivative from the left is treated below, for every $k$ at once. The starting value is $P_0(0) = 1$: by the second and third assumptions the probability of any event in an interval of length $h$ is $\lambda h + o(h)$, which tends to 0, so with probability 1 no event occurs at the single instant 0. The equation has only one solution with that starting value. Indeed $(e^{\lambda t}P_0(t))' = e^{\lambda t}(P_0' + \lambda P_0) = 0$, so $e^{\lambda t}P_0(t)$ is constant, equal to its value 1 at $t = 0$, and $P_0(t) = e^{-\lambda t}$.

*$k$ events, $k \ge 1$.* There are $k$ events in $[0, t + h]$ in one of three ways: $k$ in $[0, t]$ and none after, $k - 1$ and then exactly one, or fewer than $k - 1$ and then two or more. The last has probability $o(h)$. So

$$P_k(t + h) = P_k(t)\,(1 - \lambda h) + P_{k-1}(t)\,\lambda h + o(h), \qquad \text{and} \qquad P_k'(t) = -\lambda P_k(t) + \lambda P_{k-1}(t).$$

(The products of $P_k(t)$ or $P_{k-1}(t)$ with $o(h)$ are themselves $o(h)$, since probabilities are at most 1.) Both displays compute derivatives from the right. For the left, write the same decomposition for the intervals $[0, t - h]$ and $(t - h, t]$:

$$P_k(t) = P_k(t - h)\,(1 - \lambda h) + P_{k-1}(t - h)\,\lambda h + o(h),$$

without the second term when $k = 0$. This shows first that $P_k(t) - P_k(t - h) \to 0$ as $h \to 0$, so each $P_k$ is continuous. Then, dividing $P_k(t) - P_k(t - h) = -\lambda h\,P_k(t - h) + \lambda h\,P_{k-1}(t - h) + o(h)$ by $h$ and letting $h \to 0$, continuity gives the same value, $-\lambda P_k(t) + \lambda P_{k-1}(t)$, for the derivative from the left. So the equations hold as ordinary derivatives.

To solve these equations, put $Q_k(t) = e^{\lambda t}P_k(t)$. Then $Q_k' = e^{\lambda t}(P_k' + \lambda P_k) = \lambda Q_{k-1}$, with $Q_0(t) = 1$ and $Q_k(0) = P_k(0) = 0$ for $k \ge 1$. If $Q_{k-1}(t) = (\lambda t)^{k-1}/(k-1)!$, then integrating $Q_k' = \lambda(\lambda t)^{k-1}/(k - 1)!$ from 0 gives $Q_k(t) = (\lambda t)^k/k!$. By induction that holds for every $k$, and $P_k(t) = e^{-\lambda t}(\lambda t)^k/k!$. $\square$

Events that satisfy the three assumptions form a **Poisson process** with rate $\lambda$ (Grinstead and Snell, 1997, §5.1). The count in any interval is Poisson with mean equal to the rate times the length, and counts in disjoint intervals are independent. This is consistent with the result on sums: two adjacent intervals of lengths $s$ and $t$ hold $\text{Poisson}(\lambda s)$ and $\text{Poisson}(\lambda t)$ counts, which add to $\text{Poisson}(\lambda(s + t))$.

### Waiting times

The waiting time $T$ until the next event has a simple distribution too. There is no event within time $t$ exactly when the count in $[0, t]$ is zero, so

$$P(T > t) = P\big(N(t) = 0\big) = e^{-\lambda t}.$$

$T$ has the **exponential distribution**, with mean $1/\lambda$: events at a rate of 2 per hour arrive on average half an hour apart. The mean is an integral, since $T$ is a continuous variable, the kind that [[normal-distribution|The Normal Distribution]] defines. Its distribution function is $1 - e^{-\lambda t}$, the derivative of that is the density $\lambda e^{-\lambda t}$, and integrating by parts,

$$E[T] = \int_0^\infty t\,\lambda e^{-\lambda t}\,dt = \Big[-t e^{-\lambda t}\Big]_0^\infty + \int_0^\infty e^{-\lambda t}\,dt = 0 + \frac{1}{\lambda}.$$

The information retrieval wiki's [[crawl-freshness|Crawl Freshness]] uses the same model for changes to web pages.

**Example (an event is never overdue).** Events arrive at 2 per hour, and an hour has passed with none. The next event is no more likely to arrive within the next half hour than it was at the start. Because counts in disjoint intervals are independent, the empty hour carries no information about what comes next. The chance of waiting more than another half hour is

$$P(T > 1.5 \mid T > 1) = \frac{e^{-2 \times 1.5}}{e^{-2 \times 1}} = e^{-1} = 0.3679,$$

exactly the chance of waiting more than half an hour from the start, $P(T > 0.5)$. This is the **memoryless property** of the exponential distribution (Grinstead and Snell, 1997, §5.2). In 30 seeded simulations of 200,000 waiting times each, the share of waits longer than 1 hour that also exceeded 1.5 hours had median 0.3666 (interquartile range 0.3652 to 0.3703).

### A simulated process

The script simulated a Poisson process at rate 2 per unit time over 100,000 time units, for 30 seeds.

- Counts in intervals of length 0.5, 1 and 3 had mean and variance both close to 1, 2 and 6: medians across seeds of 1.0003 and 1.0019, 2.0007 and 2.0031, 6.0020 and 6.0000.
- The mean gap between events had median 0.4998, against $1/\lambda = 0.5$.
- The share of unit intervals with no event had median 0.1349, against $e^{-2} = 0.1353$.

The second assumption, a constant rate, is the one that real data most often violate. Telephone calls, hospital admissions and deaths all have a daily, weekly or seasonal rhythm. A process whose rate changes over time in a known way is still Poisson in each interval, with mean equal to the integral of the rate over the interval. The formal derivation above shows it. Replace the second assumption by: the probability of exactly one event in $(t, t + h]$ is $\lambda(t)h + o(h)$, with $\lambda$ a continuous function. With a rate $\lambda(t)$ the equations become $P_0' = -\lambda(t)P_0$ and $P_k' = -\lambda(t)P_k + \lambda(t)P_{k-1}$. Write $m(t) = \int_0^t \lambda(s)\,ds$, so that $m' = \lambda$. The functions $P_k(t) = e^{-m(t)}m(t)^k/k!$ satisfy the equations, as differentiating them shows:

$$P_k'(t) = -\lambda(t)\,e^{-m(t)}\frac{m(t)^k}{k!} + e^{-m(t)}\,\lambda(t)\,\frac{m(t)^{k-1}}{(k-1)!} = -\lambda(t)P_k(t) + \lambda(t)P_{k-1}(t).$$

They also have the right starting values, and the substitution $Q_k = e^{m(t)}P_k$ shows as before that they are the only solution. The trouble comes when the changes are unknown and the counts are pooled as if the rate were constant. The real data below show both cases.

## The horse kicks

Back to Bortkiewicz's soldiers. A single Poisson distribution, fitted from the mean alone, reproduces his counts for the ten comparable corps almost exactly, and for all fourteen corps a little less well.

{{figure: horse-kicks.svg | Deaths from horse kicks per army corps per year in the Prussian army, 1875 to 1894 (Bortkiewicz, 1898), against the Poisson distribution with the observed mean. For the ten corps of standard composition the fit is nearly exact. Notice that for all fourteen corps the model has slightly too few years with no deaths and with three or more, the pattern that variation in the rate between corps produces.}}

Bortkiewicz gave two tables (1898, §12, pp. 23–25). For all 14 corps over the 20 years, 280 corps-years with 196 deaths, the counts were 144, 91, 32, 11 and 2 for 0 to 4 deaths. He then set aside four corps whose composition, he noted, differed considerably from the norm:

- the Guard corps, with 134 infantry companies and 40 cavalry squadrons;
- the XI corps, with three divisions;
- the I and VI corps, with 30 and 26 cavalry squadrons against a norm of 20.

He treated the other ten as a single series of 200 corps-years.

For the ten corps, the 122 deaths in 200 corps-years give a mean of $\bar{x} = 0.61$. The Poisson probabilities with $\lambda = 0.61$, multiplied by 200, give the expected numbers of corps-years:

| Deaths | 0 | 1 | 2 | 3 | 4 | 5 or more |
|---|---|---|---|---|---|---|
| Observed | 109 | 65 | 22 | 3 | 1 | 0 |
| Expected, Poisson(0.61) | 108.7 | 66.3 | 20.2 | 4.1 | 0.6 | 0.1 |

The expected values agree to the decimal with those Bortkiewicz printed and with Fisher's (1925; 2nd ed. 1928, §15, Table 4). The sample variance of the 200 counts, with divisor $n - 1$, is 0.6110, against the mean 0.6100: a ratio of 1.0016.

**Example (pooling units with different rates).** Suppose the fourteen corps had different rates of fatal kicks, and their counts were pooled as if they shared one rate. The pooled counts would then show more years with no deaths than a single Poisson distribution with the pooled mean, and a larger variance. Low-rate corps add zeros and high-rate corps add large counts. Both statements can be proved. For the zeros: with rates $\lambda_1, \ldots, \lambda_m$ and equally many years from each corps, the pooled probability of a year with no death is the average of the $e^{-\lambda_i}$. The arithmetic mean of positive numbers is at least their geometric mean, so

$$\frac{1}{m}\sum_{i=1}^{m} e^{-\lambda_i} \ \ge\ \Big(\prod_{i=1}^{m} e^{-\lambda_i}\Big)^{1/m} = e^{-\bar{\lambda}},$$

with equality only when all the rates are equal. The right side is the probability of zero under a single Poisson with the pooled mean $\bar{\lambda}$. For the variance, the section "Why a varying rate inflates the variance" shows that the pooled counts have variance $\bar{\lambda}$ plus the variance of the rates.

For all fourteen corps, the data show that pattern. The mean is 0.70 and the variance 0.7627, a ratio of 1.090. The expected counts under a single Poisson with mean 0.70 are 139.0, 97.3, 34.1, 7.9, 1.4 and 0.2, against observed counts of 144, 91, 32, 11 and 2. There are slightly more years with no deaths and with three or more than the model predicts. That is the signature of a rate that varies between the units being pooled, and it fits Bortkiewicz's reason for setting four corps aside.

### Bortkiewicz's own expected values

His own expected values for the fourteen-corps table (143.1, 92.1, 33.8, 8.9, 2.0 and 0.6) differ from ours. He says he treated it exactly as he had his two preceding examples. In those, each unit (a state, an industrial accident insurance association) received a Poisson distribution with its own mean, and the expected frequencies were added across units. His table of counts by corps and year is hard to read in the scan. A transcription of it (Siegrist, after Andrews and Herzberg, 1985) gives exactly his two frequency tables, so we can repeat that calculation. With each corps given its own mean over the 20 years, the expected numbers are 143.5, 91.7, 33.2, 9.0, 2.1 and 0.5. These are much closer to his printed values than the single-mean values are, though not identical. His method was probably of this kind; we cannot account for the remaining differences.

### Fisher's index of dispersion

Fisher (1925; 2nd ed. 1928, §16) gave the test, still used, of whether a ratio of variance to mean is too large for a Poisson model. For counts $x_1, \ldots, x_n$ with mean $\bar{x}$, the **index of dispersion** is

$$\chi^2 = \frac{\sum_{i=1}^{n}(x_i - \bar{x})^2}{\bar{x}} = \frac{(n - 1)s^2}{\bar{x}}.$$

For true Poisson samples it is distributed approximately as chi-square with $n - 1$ degrees of freedom. That statement is Fisher's and is cited, not proved here. His reasoning: if the counts are Poisson, $\bar{x}$ estimates the variance as well as the mean. The statistic is then the familiar sum of squared deviations divided by the variance. That sum has the chi-square distribution for normal data, as [[confidence-intervals-for-a-mean|Confidence Intervals for a Mean]] shows (the same article defines the chi-square distribution), and approximately so for Poisson counts that are not too small. The simulation at the end of this section tests the approximation for counts of the size used later in the article.

- Values far above $n - 1$ indicate more variation than the Poisson allows (**overdispersion**).
- Values far below it indicate less (**underdispersion**), as in a binomial with a large $p$ or counts more regular than chance.

For the ten corps, $\chi^2 = 199.31$ on 199 degrees of freedom, with an upper-tail $p$-value of 0.48: no evidence against the Poisson. For all fourteen, $\chi^2 = 304.00$ on 279 degrees of freedom, $p = 0.15$. The excess variation is visible but not, with 280 small counts, statistically clear. With counts this small the chi-square distribution is only an approximation. The script therefore also simulated the statistic given the total number of deaths, with each death equally likely to fall in any corps-year (20,000 tables for each of 30 seeds). The share of tables with a statistic at least as large as the observed one had median 0.50 for the ten corps and 0.16 for the fourteen, against 0.48 and 0.15 from the chi-square distribution. The conclusions are the same.

Does the chi-square approximation hold for the larger counts used next? The script drew 2,000 samples of 313 independent Poisson counts with mean 122.67, for each of 30 seeds. The test at the 5% level rejected in a share of samples with median 0.0495 (interquartile range 0.0475 to 0.0534), as it should.

## Overdispersion in weekly deaths

Modern vital statistics give both answers: one cause of death behaves as a Poisson count, and deaths from all causes do not. The National Center for Health Statistics publishes the number of deaths in each state in each week, by the week in which they occurred, for 2014 to 2019 (National Center for Health Statistics, 2021). Iowa recorded a mean of 570.52 deaths a week from all causes over the 313 weeks, and 122.67 a week from cancer (malignant neoplasms, ICD-10 codes C00 to C97).

{{figure: iowa-weekly-deaths.svg | Weekly deaths in Iowa, 2014 to 2019, from all causes (top) and from cancer (bottom). The shaded band is the mean plus or minus two Poisson standard deviations, twice the square root of the mean. Notice that cancer deaths scatter within the band as a Poisson count would, while all-cause deaths rise every winter, with peaks that differ from year to year, and spend long stretches outside the band.}}

| Iowa, 313 weeks | Mean | Variance | Variance/mean | $\chi^2$ (312 df) | $p$ |
|---|---|---|---|---|---|
| Cancer deaths | 122.67 | 117.49 | 0.958 | 298.8 | 0.69 |
| All-cause deaths | 570.52 | 2,196.66 | 3.850 | 1,201.3 | < 0.001 |

Cancer deaths behave as a Poisson count:

- their variance is within a few percent of the mean, and the index of dispersion is unremarkable;
- the weekly counts, from 97 to 160, stay almost entirely within two Poisson standard deviations of the mean;
- the yearly means barely move (from 120.9 to 124.2), and there is little seasonal pattern.

Each week, a large population faces a small and nearly constant probability of death from cancer. That is the setting of the binomial limit.

All-cause deaths do not behave as a Poisson count. Their variance is 3.85 times their mean, and the index of dispersion, 1,201 on 312 degrees of freedom, rules out the Poisson model beyond doubt. The figure shows why. Deaths from all causes rise every winter, the season of influenza and other respiratory infections, and the winter peaks differ in height from year to year. The rate is not constant, which breaks the second assumption of the Poisson process. The counts were also drifting upward, from a yearly mean of 556.3 in 2014 to 587.5 in 2019.

Removing the average seasonal pattern takes away part of the excess. Subtract from each week the mean for that week number over the six years. The residual variance is 1,000.55 (on 260 degrees of freedom), a ratio of 1.754 to the mean. The summer weeks alone (weeks 23 to 35, 78 weeks) have a ratio of 1.566. The remaining excess comes from the year-to-year differences in the winter peaks, the upward trend, and shorter-lived changes in the rate. A fixed seasonal pattern captures none of these.

### Why a varying rate inflates the variance

Here is the idea in one sentence. A count whose rate wanders varies for two reasons, the Poisson chance at a given rate and the wandering of the rate itself, and the two variances add.

Suppose the count in each week is Poisson given that week's rate $\Lambda$, but the rate itself varies from week to week, with mean $\mu$ and variance $\operatorname{Var}(\Lambda)$. The law of total variance, proved in [[random-variables-expectation-and-variance|Random Variables, Expectation and Variance]] and used for clusters in [[binomial-distribution|The Binomial Distribution]], gives

$$\operatorname{Var}(X) = E[\operatorname{Var}(X \mid \Lambda)] + \operatorname{Var}(E[X \mid \Lambda]) = E[\Lambda] + \operatorname{Var}(\Lambda) = \mu + \operatorname{Var}(\Lambda),$$

because a Poisson count with mean $\Lambda$ has $E[X \mid \Lambda] = \Lambda$ and $\operatorname{Var}(X \mid \Lambda) = \Lambda$. (That article proves the law for a rate with finitely many values, which covers the 313 weekly rates here. For a rate with a continuous distribution, such as the gamma below, the sums become integrals.) So the excess of the variance over the mean measures the variance of the underlying rate. For Iowa's all-cause deaths, $\operatorname{Var}(\Lambda) = 2{,}196.66 - 570.52 = 1{,}626.1$, a standard deviation of 40.3 deaths a week, or 7.1% of the mean.

Why does a rate that varies by only 7% produce a variance nearly four times the Poisson value? The Poisson part of the variance grows like $\mu$, while the part due to the varying rate grows like $\mu^2$. Write $c$ for the coefficient of variation of the rate, its standard deviation divided by its mean, so that $\operatorname{Var}(\Lambda) = c^2\mu^2$. The ratio of variance to mean is then $(\mu + c^2\mu^2)/\mu = 1 + c^2\mu$. For Iowa, $1 + 0.0707^2 \times 570.52$ recovers the observed 3.850.

That relation predicts that larger states have larger ratios. Of the 54 jurisdictions in the file, 51 have no suppressed weeks for these two causes. (Alaska and Wyoming have a few weeks of cancer deaths withheld because they were between 1 and 9, and the national total is excluded.) The 51 are 48 states, the District of Columbia, New York City, which the file reports apart from the rest of New York State, and Puerto Rico.

{{figure: dispersion-by-state.svg | Variance against mean of weekly deaths, 2014 to 2019, for 51 states and other reporting areas, on logarithmic scales. Cancer deaths (circles) follow the dashed line where variance equals mean, as a Poisson count would, drifting above it in a few areas, mostly the largest. Notice that all-cause deaths (squares) lie above the line everywhere, and further above it the larger the state.}}

For cancer, the ratio of variance to mean has a median of 1.090 across the 51 areas (range 0.807 to 1.829). The largest ratios belong to Florida, Texas, Arizona and California. In each of them except California, weekly cancer deaths rose markedly over the six years; in Texas, from a yearly mean of 755.0 in 2014 to 806.4 in 2019. Removing a straight-line trend lowers the ratio:

- for Florida, from 1.829 to 1.631;
- for Arizona, from 1.524 to 1.393;
- for Texas, from 1.656 to 1.236;
- for California, only from 1.481 to 1.453.

A slow change in the rate is part of the excess, magnified, as the formula above says, by the size of the mean, but not all of it.

For all-cause deaths the median ratio is 4.728. It ranges from 1.432 to 35.58 in California, which averaged 5,027.7 deaths a week. Since the ratio is $1 + c^2\mu$, a seasonal swing of similar relative size (a coefficient of variation $c$ of 7.1% in Iowa and, as a worked problem below computes, 8.3% in California) makes Iowa's variance four times its mean and California's thirty-six times.

### Models for overdispersed counts

Methods that assume Poisson variance understate standard errors, and the confidence intervals for rates from [[rates-in-public-health|Rates in Public Health]] become too narrow. Three remedies are common:

1. Model the variation in the rate directly, for example by giving each week of the year its own expected value. This is how excess deaths during an epidemic are measured.
2. Scale the Poisson variance up by an estimated factor, the ratio of variance to mean.
3. Use a distribution with an extra parameter.

The best known distribution of the third kind is the **negative binomial**. It is the distribution of a Poisson count whose mean varies according to a gamma distribution with shape $k$. Its variance is $\mu + \mu^2/k$, a special case of the formula above with $\operatorname{Var}(\Lambda) = \mu^2/k$. That is the variance of a gamma distribution with shape $k$ and mean $\mu$. Its density is proportional to $x^{k-1}e^{-x/\theta}$ on $x > 0$, with scale $\theta = \mu/k$ and normalizing constant $\Gamma(k)\theta^k$, where $\Gamma(k) = \int_0^\infty u^{k-1}e^{-u}\,du$ is the gamma function. Substituting $u = x/\theta$ gives $E[\Lambda^r] = \theta^r\,\Gamma(k + r)/\Gamma(k)$, and $\Gamma(k + 1) = k\Gamma(k)$ by integration by parts. So $E[\Lambda] = k\theta = \mu$, $E[\Lambda^2] = k(k + 1)\theta^2$, and $\operatorname{Var}(\Lambda) = k\theta^2 = \mu^2/k$.

Mixing the Poisson probabilities over this density gives the distribution itself:

$$P(X = x) = \int_0^\infty \frac{e^{-\lambda}\lambda^x}{x!}\cdot\frac{\lambda^{k-1}e^{-\lambda/\theta}}{\Gamma(k)\theta^k}\,d\lambda = \frac{1}{x!\,\Gamma(k)\theta^k}\int_0^\infty \lambda^{x+k-1}e^{-\lambda(1 + 1/\theta)}\,d\lambda.$$

The substitution $u = \lambda(1 + 1/\theta)$ turns the last integral into $\Gamma(x + k)\,\big(\theta/(1 + \theta)\big)^{x+k}$, and so

$$P(X = x) = \frac{\Gamma(x + k)}{x!\,\Gamma(k)}\Big(\frac{1}{1 + \theta}\Big)^{k}\Big(\frac{\theta}{1 + \theta}\Big)^{x}, \qquad x = 0, 1, 2, \ldots$$

This is the pmf of the negative binomial distribution with shape $k$ and mean $k\theta = \mu$. The script confirms the formula against numerical integration and against the library's negative binomial.

**Example (a common misstatement).** "Overdispersion means the events are not independent." Dependence between events is one cause. A rate that varies, with the events still independent given the rate, is another, and it is the one the weekly deaths show: each week's deaths can be independent of one another while the weekly rate rises every winter.

The script checked this by simulation. It drew a gamma rate with shape 2 and mean 10 and then a Poisson count with that rate, 200,000 times for each of 30 seeds. The variance had median 60.07, against $10 + 100/2 = 60$. The probability of exactly 5 events had median 0.0669, against 0.0670 from the negative binomial and 0.0378 from the Poisson with the same mean. For Iowa's all-cause deaths, $k = \mu^2/\operatorname{Var}(\Lambda) = 200.2$.

The information retrieval wiki's [[two-poisson-model|2-Poisson Model]] meets the same problem in a different setting. The number of times a word occurs in a document is badly overdispersed relative to a single Poisson, because documents differ in how much they are about the word. A mixture of two Poisson distributions is one answer.

## The normal approximation

For large $\lambda$, the Poisson distribution is close to normal with mean $\lambda$ and standard deviation $\sqrt{\lambda}$. The reason, for a whole number $\lambda = n$: by the result on sums, a $\text{Poisson}(n)$ count has the distribution of a sum of $n$ independent $\text{Poisson}(1)$ counts, each with mean 1 and variance 1. [[central-limit-theorem|The central limit theorem]] applies to that sum, so the distribution function of $(X - n)/\sqrt{n}$ approaches the standard normal one as $n$ grows.

For $\lambda$ that is not a whole number, write $\lambda = n + r$ with $n$ a whole number and $0 \le r < 1$. By the result on sums, the count has the distribution of $X_n + R$, a $\text{Poisson}(n)$ count plus an independent $\text{Poisson}(r)$ count. Then

$$\frac{X - \lambda}{\sqrt{\lambda}} = \sqrt{\frac{n}{\lambda}}\cdot\frac{X_n - n}{\sqrt{n}} + \frac{R - r}{\sqrt{\lambda}}.$$

As $\lambda$ grows, the factor $\sqrt{n/\lambda}$ tends to 1. The last term converges in probability to 0, since by Chebyshev's inequality $P(\lvert R - r\rvert \ge \varepsilon\sqrt{\lambda}) \le r/(\varepsilon^2\lambda) \le 1/(\varepsilon^2\lambda)$. A factor that tends to 1 and an added term that tends to 0 in probability do not change a limit in distribution. That is Slutsky's theorem, which [[central-limit-theorem|The Central Limit Theorem]] states, proves for a factor and cites for an added term. So the normal limit holds for every large $\lambda$, with that one step resting on the cited theorem.

The skewness $1/\sqrt{\lambda}$ measures how far from normal the count still is.

**Example (a common misstatement).** "For $\lambda$ above about 10, a Poisson count is $N(\lambda, \sqrt{\lambda})$." Two things in the sentence need care. First, the notation: here the second argument is the standard deviation, $\sqrt{\lambda}$, while other sources write $N(\lambda, \lambda)$ with the variance; both describe the same curve, so it pays to see which convention a formula uses. Second, the threshold: the approximation is accurate in the center of the distribution, but the table below shows that it leaves the two tails unequal well beyond $\lambda = 10$.

**Example (which tail the normal approximation underestimates).** In every row of the table below, the normal approximation underestimates the upper tail of the Poisson count and overestimates the lower. That is the direction its right skew suggests, since the normal curve is symmetric. The script compared exact tail probabilities two standard deviations from the mean with the continuity-corrected normal approximation:

| $\lambda$ | Lower tail | Exact | Normal | Upper tail | Exact | Normal |
|---|---|---|---|---|---|---|
| 4 | $X \le 0$ | 0.0183 | 0.0401 | $X \ge 8$ | 0.0511 | 0.0401 |
| 25 | $X \le 15$ | 0.0223 | 0.0287 | $X \ge 35$ | 0.0338 | 0.0287 |
| 122.67 | $X \le 100$ | 0.0201 | 0.0227 | $X \ge 145$ | 0.0267 | 0.0244 |

The normal curve, being symmetric, puts equal probability in both tails. The Poisson puts more in the upper tail at every $\lambda$; even at $\lambda = 122.67$ the two tails differ by a third. This is why the exact Poisson limits of [[rates-in-public-health|Rates in Public Health]], built from the gamma distribution, are preferred for counts below about 100, and they are what NCHS uses, as that article documents from the NCHS report it cites.

## Worked problems

The four problems are posed on this article's own examples, not taken from the course text: the binomial limit with mean 0.7, Bortkiewicz's ten corps, a process at 2 events per hour, and the weekly deaths. The script named under "In Python" checks every number.

**Problem 1 (the Poisson approximation to a binomial).** *Each of 20 people independently has probability 0.035 of an event. Find the probability of two or more events exactly and by the Poisson approximation, and compare the error with Le Cam's bound.*

*Solution.* The count is $\text{Bin}(20, 0.035)$, with mean $np = 0.7$. "Two or more" is the complement of "none or one". Exactly,

$$P(X = 0) = 0.965^{20} = 0.4904, \qquad P(X = 1) = 20 \times 0.035 \times 0.965^{19} = 0.3557,$$

so $P(X \ge 2) = 1 - 0.4904 - 0.3557 = 0.1539$. The Poisson distribution with $\lambda = 0.7$ gives

$$P(X = 0) = e^{-0.7} = 0.4966, \qquad P(X = 1) = 0.7\,e^{-0.7} = 0.3476,$$

so $P(X \ge 2) = 1 - 0.4966 - 0.3476 = 0.1558$. The error is 0.0019. It must be at most the total variation distance, since that distance is the largest error over all events; the table gives 0.0090 for $n = 20$. Le Cam's bound is $np^2 = 20 \times 0.035^2 = 0.0245$. So $0.0019 \le 0.0090 \le 0.0245$: the bound holds with room to spare, and this particular event is approximated better than the worst one.

**Problem 2 (two or more deaths, and the index of dispersion by hand).** *For Bortkiewicz's ten corps, with 109, 65, 22, 3 and 1 corps-years having 0, 1, 2, 3 and 4 deaths: (a) find the Poisson probability of two or more deaths in a corps-year and compare the expected number of such corps-years with the observed number; (b) compute the mean, the sample variance and the index of dispersion from the frequency table.*

*Solution.* (b) first, since (a) needs the mean. There are $n = 109 + 65 + 22 + 3 + 1 = 200$ corps-years. The sums come from the table, each value weighted by its frequency:

$$\sum x = 65(1) + 22(2) + 3(3) + 1(4) = 122, \qquad \sum x^2 = 65(1) + 22(4) + 3(9) + 1(16) = 196.$$

The mean is $\bar{x} = 122/200 = 0.61$. The sum of squared deviations is $\sum x^2 - (\sum x)^2/n = 196 - 122^2/200 = 196 - 74.42 = 121.58$. So the sample variance is $s^2 = 121.58/199 = 0.6110$, and the index of dispersion is

$$\chi^2 = \frac{121.58}{0.61} = 199.31$$

on $n - 1 = 199$ degrees of freedom, the value reported above. A chi-square variable with 199 degrees of freedom has mean 199, so the statistic sits almost exactly where a Poisson sample puts it.

(a) With $\lambda = 0.61$, $P(X = 0) = e^{-0.61} = 0.5434$ and $P(X = 1) = 0.61\,e^{-0.61} = 0.3314$, so

$$P(X \ge 2) = 1 - 0.5434 - 0.3314 = 0.1252.$$

Among 200 corps-years the expected number with two or more deaths is $200 \times 0.1252 = 25.0$. The observed number is $22 + 3 + 1 = 26$.

**Problem 3 (a Poisson process at 2 events per hour).** *Events occur as a Poisson process at 2 per hour. Find (a) the probability of at least 3 events in 90 minutes; (b) the probability that the wait for the next event exceeds 45 minutes; (c) the median waiting time; (d) the probability of at least 3 events in 90 minutes given that the first 30 minutes had none.*

*Solution.* (a) The count in 1.5 hours is Poisson with mean $\lambda t = 2 \times 1.5 = 3$. Then

$$P(N \le 2) = e^{-3}\Big(1 + 3 + \frac{3^2}{2}\Big) = 0.049787 \times 8.5 = 0.4232, \qquad P(N \ge 3) = 1 - 0.4232 = 0.5768.$$

(b) The wait exceeds $t = 0.75$ hours exactly when there is no event in that time: $P(T > 0.75) = e^{-2 \times 0.75} = e^{-1.5} = 0.2231$.

(c) The median $m$ satisfies $P(T > m) = e^{-2m} = \tfrac12$, so $m = \ln 2/2 = 0.3466$ hours, or 20.8 minutes. It is shorter than the mean wait of 30 minutes because the exponential distribution is skewed to the right.

(d) Counts in disjoint intervals are independent, so the empty first half hour changes nothing about the remaining hour. All 3 events must fall in that hour, whose count is Poisson with mean $2 \times 1 = 2$:

$$P(N \ge 3) = 1 - e^{-2}\Big(1 + 2 + \frac{2^2}{2}\Big) = 1 - 0.135335 \times 5 = 1 - 0.6767 = 0.3233.$$

The answer is lower than in (a) because one third of the 90 minutes has passed without an event, not because the process remembers it.

**Problem 4 (the varying rate behind California's deaths).** *California averaged 5,027.7 deaths a week from all causes, with a ratio of variance to mean of 35.58. Find the variance and the coefficient of variation of the underlying weekly rate, the shape $k$ of the negative binomial with the same mean and variance, and the ratio California would have with Iowa's coefficient of variation.*

*Solution.* The variance of the counts is 178,879, the mean 5,027.7 times the unrounded ratio 35.578 (all values are computed before rounding). By the formula $\operatorname{Var}(X) = \mu + \operatorname{Var}(\Lambda)$,

$$\operatorname{Var}(\Lambda) = 178{,}879 - 5{,}028 = 173{,}851,$$

a standard deviation of 417.0 deaths a week. The coefficient of variation of the rate is $c = 417.0/5{,}027.7 = 0.0829$, or 8.3%. Substituting back, $1 + c^2\mu$ with the unrounded $c$ returns the ratio 35.58. A Poisson count with this mean would have standard deviation $\sqrt{5{,}027.7} = 70.9$; the weekly counts have 422.9.

The negative binomial with variance $\mu + \mu^2/k$ matches when $\mu^2/k = \operatorname{Var}(\Lambda)$, so $k = \mu^2/\operatorname{Var}(\Lambda) = 1/c^2 = 145.4$.

With Iowa's $c = 0.0707$ the ratio would be $1 + 0.0707^2 \times 5{,}027.7 = 26.12$. California's observed 35.58 is larger because its rate varies a little more in relative terms, 8.3% against 7.1%. Most of the difference between the two states' ratios, 3.85 against 35.58, comes from the factor $\mu$, the size of the state.

## Summary

| Quantity | Formula |
|---|---|
| pmf | $P(X = k) = e^{-\lambda}\lambda^k/k!$, $k = 0, 1, 2, \ldots$ |
| Mean and variance | both $\lambda$; standard deviation $\sqrt{\lambda}$ |
| Binomial limit | $\text{Bin}(n, \lambda/n) \to \text{Poisson}(\lambda)$ as $n \to \infty$ |
| Sums | independent $\text{Poisson}(\lambda) + \text{Poisson}(\mu) = \text{Poisson}(\lambda + \mu)$ |
| Poisson process | $N(t) \sim \text{Poisson}(\lambda t)$; waiting time $P(T > t) = e^{-\lambda t}$, mean $1/\lambda$ |
| Index of dispersion | $\sum (x_i - \bar{x})^2/\bar{x} \approx \chi^2_{n-1}$ under the Poisson |
| Varying rate | $\operatorname{Var}(X) = \mu + \operatorname{Var}(\Lambda)$; ratio $1 + c^2\mu$ |
| Negative binomial | variance $\mu + \mu^2/k$ |

## What we have learned

Counts of rare events in a large population follow the Poisson distribution, the limit of the binomial with $np = \lambda$ fixed. Its mean and variance are both $\lambda$, and independent Poisson counts add. Events at a constant rate in time give the same distribution, with memoryless exponential waiting times. Bortkiewicz's ten corps fit it from their mean of 0.61 alone, and so do weekly cancer deaths in Iowa. All-cause deaths do not: a rate that swings by about 7% makes their variance 3.85 times their mean, and the excess grows with the size of the state.

Heights, blood pressures and the means of samples are not whole-number counts. [[normal-distribution|The Normal Distribution]] shows how probabilities are assigned to measurements that can take any value in an interval, and why one bell-shaped curve describes so many of them.

## In Python

```python
from scipy import stats
import numpy as np

kicks = np.repeat([0, 1, 2, 3, 4], [109, 65, 22, 3, 1])   # Bortkiewicz, ten corps
lam = kicks.mean()                                          # 0.61
print(200 * stats.poisson.pmf(range(5), lam))               # 108.7, 66.3, 20.2, 4.1, 0.6
chi2 = ((kicks - lam) ** 2).sum() / lam                     # index of dispersion: 199.31
print(chi2, stats.chi2.sf(chi2, len(kicks) - 1))            # upper-tail p about 0.48
```

Every number in this article is computed by `tools/experiments/applied-statistics/poisson-distribution.py` in the site's repository, with the horse-kick tables and the NCHS weekly death counts loaded by `distdata.py` beside it.

## References

- Bortkiewicz, L. von (1898). *Das Gesetz der kleinen Zahlen*. B. G. Teubner, Leipzig. §12, pp. 23–25 (deaths from horse kicks in the Prussian army). Scan: https://archive.org/details/dasgesetzderklei00bortrich
- Fisher, R. A. (1925). *Statistical Methods for Research Workers*. Oliver and Boyd, Edinburgh. Read in the 2nd ed. (1928), §15 (Discontinuous distributions: the Poisson series, Table 4, Bortkiewicz's data) and §16 (Small samples of a Poisson series: the index of dispersion). Scan: https://archive.org/details/statisticalmethoe2fish
- Grinstead, C. M., and Snell, J. L. (1997). *Introduction to Probability* (2nd rev. ed.), §5.1 (the Poisson distribution as a limit of Bernoulli trials, and the process of occurrences in time) and §5.2 (the exponential density and its memoryless property). American Mathematical Society.
- Le Cam, L. (1960). An approximation theorem for the Poisson binomial distribution. *Pacific Journal of Mathematics*, 10(4), 1181–1197.
- National Center for Health Statistics (2021). *Weekly Counts of Deaths by State and Select Causes, 2014–2019*. Centers for Disease Control and Prevention, data.cdc.gov dataset 3yf8-kanr. https://data.cdc.gov/NCHS/Weekly-Counts-of-Deaths-by-State-and-Select-Causes/3yf8-kanr
- NIST/SEMATECH. *e-Handbook of Statistical Methods*, §1.3.6.6.19 (Poisson distribution). National Institute of Standards and Technology. https://www.itl.nist.gov/div898/handbook/
- O'Connor, J. J., and Robertson, E. F. (2002). Siméon Denis Poisson. *MacTutor History of Mathematics Archive*, University of St Andrews. https://mathshistory.st-andrews.ac.uk/Biographies/Poisson/
- Pagano, M., Gauvreau, K., and Mattie, H. (2022). *Principles of Biostatistics* (3rd ed.). CRC Press. The course text.
- Siegrist, K. Prussian horse-kick data. *Random* (Probability, Mathematical Statistics, Stochastic Processes), after Andrews, D. F., and Herzberg, A. M. (1985), *Data*, Springer. https://www.randomservices.org/random/data/HorseKicks.html
