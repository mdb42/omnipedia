---
title: The Poisson Distribution
summary: The distribution of counts of rare events. The Poisson probability derived as the limit of the binomial, with its mean and variance both equal to lambda; sums of independent Poisson counts; the Poisson process, its time scaling and exponential waiting times; Bortkiewicz's horse-kick deaths in the Prussian army, tested with Fisher's index of dispersion; and the normal approximation with its unequal tails. Worked problems on the Poisson approximation, the horse-kick table and a process at 2 events per hour.
tags: statistics, biostatistics, probability, Poisson distribution, rare events, Poisson process, exponential distribution, index of dispersion, horse kicks, normal approximation
parent: theoretical-probability-distributions
---

Counts of a rare event in a large population follow the Poisson distribution, $P(X = k) = e^{-\lambda}\lambda^k/k!$, derived here as the limit of $\text{Bin}(n, \lambda/n)$ as $n$ grows. The article proves that its mean and variance are both $\lambda$ and that independent Poisson counts add. Events at a constant rate in time, a Poisson process, give $\text{Poisson}(\lambda t)$ counts with memoryless exponential waiting times of mean $1/\lambda$. Bortkiewicz's deaths from horse kicks in ten Prussian army corps, 1875 to 1894, fit the distribution from their mean of 0.61 alone: Fisher's index of dispersion is 199.31 on 199 degrees of freedom ($p = 0.48$). For large $\lambda$ the count is close to normal, but the normal approximation underestimates the upper tail even at $\lambda = 122.67$.

From 1875 to 1894 the Prussian army recorded, for each of its army corps and each year, the number of soldiers killed by the kick of a horse. In 1898 Ladislaus von Bortkiewicz tabulated the counts for the 200 corps-years of ten comparable corps: 109 years with no such death, 65 with one, 22 with two, 3 with three and 1 with four. Nobody recorded how many men were at risk or how likely each was to be kicked. Can the pattern of counts be predicted from their average alone?

It can. These are counts of a rare event, in a population of thousands of men each with a tiny chance of the accident in a given year. Bortkiewicz showed that they follow the distribution that Siméon-Denis Poisson had published in 1837 for events with a very small chance in a very large number of trials (Bortkiewicz, 1898, §12; O'Connor and Robertson, 2002). Fisher reprinted the table in *Statistical Methods for Research Workers* as his first example of the Poisson series (Fisher, 1925; 2nd ed. 1928, §15), and it has remained a standard textbook example.

Counts like these are everywhere in public health: deaths in a county in a year, cases of a disease in a week, admissions to an emergency department in an hour. The [[rates-and-standardization|Rates and Standardization]] unit modeled the numerator of every rate as a Poisson count and built its confidence intervals on that model. This article supplies the model. It assumes [[binomial-distribution|The Binomial Distribution]] and the rules for expected values and variances of [[random-variables-expectation-and-variance|Random Variables, Expectation and Variance]].

First we derive the **Poisson distribution** as the limit of the binomial, and prove its central property: the variance equals the mean. Then we describe the Poisson process, which produces the same distribution for events in time. Next we test the model on the horse kicks, with Fisher's index of dispersion. Finally we compare the distribution with the normal curve it approaches. The next article, [[overdispersion-in-count-data|Overdispersion in Count Data]], tests the model on weekly death counts, where the result cuts both ways: weekly cancer deaths in Iowa fit the Poisson almost exactly, while weekly deaths from all causes vary nearly four times as much as the model allows.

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

**Example (the spread of a Poisson count).** A Poisson count with mean 100 typically falls about 10 from its mean, and one with mean 10,000 about 100, because the standard deviation is $\sqrt{\lambda}$. The relative spread, $1/\sqrt{\lambda}$, shrinks from 10% to 1%. That is why a rate based on many events is more precise than one based on few, whatever the size of the population. [[crude-rates-and-their-precision|Crude Rates and Their Precision]] turns this into the relative standard error $1/\sqrt{D}$ for $D$ deaths.

Equality of mean and variance is the property that makes the Poisson model testable. Three kinds of count differ here:

- A binomial count has variance less than its mean, by the factor $1 - p$.
- A Poisson count has variance equal to its mean.
- Counts from a population whose rate varies have variance greater than their mean, as [[overdispersion-in-count-data|Overdispersion in Count Data]] proves.

Comparing the variance of observed counts with their mean is therefore the first test of the model. Within the natural exponential families the property even identifies the Poisson: [[exponential-families|Exponential Families]] proves that one whose variance equals its mean, for every mean in $(0, \infty)$, is the Poisson family (Theorem 4).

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

So deaths can be added across days, counties or age groups and remain Poisson, as long as the parts are independent. This is also what makes the method of [[indirect-standardization-and-the-standardized-mortality-ratio|Indirect Standardization and the Standardized Mortality Ratio]] work. The observed deaths in a study population, summed over age groups, form a single Poisson count to compare with its expected value.

The result extends to any number of independent Poisson counts by adding them one at a time. Three counts are independent when $P(X_1 = a, X_2 = b, X_3 = c)$ is the product of the three separate probabilities for all values, and likewise for more. The sum of the first two is then independent of the third:

$$P(X_1 + X_2 = m,\ X_3 = c) = \sum_{k=0}^{m} P(X_1 = k)\,P(X_2 = m - k)\,P(X_3 = c) = P(X_1 + X_2 = m)\,P(X_3 = c).$$

So $X_1 + X_2$ is a Poisson count independent of $X_3$, the two-count result applies again, and by induction the sum of any number of independent Poisson counts is Poisson with the sum of their means. [[moment-generating-and-characteristic-functions|Moment Generating and Characteristic Functions]] reaches the same result by multiplying moment generating functions, given the uniqueness theorem that it cites.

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

Events that satisfy the three assumptions form a **Poisson process** with rate $\lambda$. Grinstead and Snell (1997, §5.1) derive the Poisson distribution from the same assumptions, by the binomial argument above, without using that name. The count in any interval is Poisson with mean equal to the rate times the length, and counts in disjoint intervals are independent. This is consistent with the result on sums: two adjacent intervals of lengths $s$ and $t$ hold $\text{Poisson}(\lambda s)$ and $\text{Poisson}(\lambda t)$ counts, which add to $\text{Poisson}(\lambda(s + t))$. [[poisson-regression|Poisson Regression and Rate Models]] builds regression models for death rates on the same assumption of a constant rate, with the logarithm of the person-time as an offset. [[poisson-processes|The Poisson Process]] proves that this description agrees with two others, one through independent Poisson counts in intervals and one through independent exponential gaps between events (its Theorem 1).

### Waiting times

The waiting time $T$ until the next event has a simple distribution too. There is no event within time $t$ exactly when the count in $[0, t]$ is zero, so

$$P(T > t) = P\big(N(t) = 0\big) = e^{-\lambda t}.$$

$T$ has the **exponential distribution**, with mean $1/\lambda$: events at a rate of 2 per hour arrive on average half an hour apart. The mean is an integral, since $T$ is a continuous variable, the kind that [[normal-distribution|The Normal Distribution]] defines. Its distribution function is $1 - e^{-\lambda t}$, the derivative of that is the density $\lambda e^{-\lambda t}$, and integrating by parts,

$$E[T] = \int_0^\infty t\,\lambda e^{-\lambda t}\,dt = \Big[-t e^{-\lambda t}\Big]_0^\infty + \int_0^\infty e^{-\lambda t}\,dt = 0 + \frac{1}{\lambda}.$$

The information retrieval wiki's [[crawl-freshness|Crawl Freshness]] uses the same model for changes to web pages.

**Example (an event is never overdue).** Events arrive at 2 per hour, and an hour has passed with none. The next event is no more likely to arrive within the next half hour than it was at the start. Because counts in disjoint intervals are independent, the empty hour carries no information about what comes next. The chance of waiting more than another half hour is

$$P(T > 1.5 \mid T > 1) = \frac{e^{-2 \times 1.5}}{e^{-2 \times 1}} = e^{-1} = 0.3679,$$

exactly the chance of waiting more than half an hour from the start, $P(T > 0.5)$. This is the **memoryless property** of the exponential distribution (Grinstead and Snell, 1997, §5.2). In the language of survival analysis it is a constant hazard, a rate of events among those still waiting that does not change with time ([[censoring-and-survival-functions|Censoring, Survival Functions and Hazards]], the example after Theorem 1). In 30 seeded simulations of 200,000 waiting times each, the share of waits longer than 1 hour that also exceeded 1.5 hours had median 0.3666 (interquartile range 0.3652 to 0.3703).

### A simulated process

The script simulated a Poisson process at rate 2 per unit time over 100,000 time units, for 30 seeds.

- Counts in intervals of length 0.5, 1 and 3 had mean and variance both close to 1, 2 and 6: medians across seeds of 1.0003 and 1.0019, 2.0007 and 2.0031, 6.0020 and 6.0000.
- The mean gap between events had median 0.4998, against $1/\lambda = 0.5$.
- The share of unit intervals with no event had median 0.1349, against $e^{-2} = 0.1353$.

The second assumption, a constant rate, is the one that real data most often violate. Telephone calls, hospital admissions and deaths all have a daily, weekly or seasonal rhythm. A process whose rate changes over time in a known way is still Poisson in each interval, with mean equal to the integral of the rate over the interval. The formal derivation above shows it. Replace the second assumption by: the probability of exactly one event in $(t, t + h]$ is $\lambda(t)h + o(h)$, with $\lambda$ a continuous function. With a rate $\lambda(t)$ the equations become $P_0' = -\lambda(t)P_0$ and $P_k' = -\lambda(t)P_k + \lambda(t)P_{k-1}$. Write $m(t) = \int_0^t \lambda(s)\,ds$, so that $m' = \lambda$. The functions $P_k(t) = e^{-m(t)}m(t)^k/k!$ satisfy the equations, as differentiating them shows:

$$P_k'(t) = -\lambda(t)\,e^{-m(t)}\frac{m(t)^k}{k!} + e^{-m(t)}\,\lambda(t)\,\frac{m(t)^{k-1}}{(k-1)!} = -\lambda(t)P_k(t) + \lambda(t)P_{k-1}(t).$$

They also have the right starting values, and the substitution $Q_k = e^{m(t)}P_k$ shows as before that they are the only solution. The trouble comes when the changes are unknown and the counts are pooled as if the rate were constant. The weekly deaths of [[overdispersion-in-count-data|Overdispersion in Count Data]] show both cases.

## The horse kicks

Back to Bortkiewicz's soldiers. A single Poisson distribution, fitted from the mean alone, reproduces his counts for the ten comparable corps almost exactly, and for all fourteen corps a little less well.

{{figure: horse-kicks.svg | Deaths from horse kicks per army corps per year in the Prussian army, 1875 to 1894 (Bortkiewicz, 1898), against the Poisson distribution with the observed mean. For the ten corps of standard composition the fit is nearly exact. Notice that for all fourteen corps the model has slightly too few years with no deaths and with three or more, the pattern that variation in the rate between corps produces.}}

Bortkiewicz gave two tables (1898, §12, pp. 23–25). For all 14 corps over the 20 years, 280 corps-years with 196 deaths, the counts were 144, 91, 32, 11 and 2 for 0 to 4 deaths. He then set aside four corps whose composition, he noted, differed considerably from the norm:

- the Guard corps, with 134 infantry companies and 40 cavalry squadrons;
- the XI corps, with three divisions;
- the I and VI corps, with 30 and 26 cavalry squadrons against a norm of 20.

He treated the other ten as a single series of 200 corps-years.

For the ten corps, the 122 deaths in 200 corps-years give a mean of $\bar{x} = 0.61$. (The sample mean is the maximum likelihood estimate of $\lambda$; [[maximum-likelihood-estimation|Maximum Likelihood Estimation]] derives it.) The Poisson probabilities with $\lambda = 0.61$, multiplied by 200, give the expected numbers of corps-years:

| Deaths | 0 | 1 | 2 | 3 | 4 | 5 or more |
|---|---|---|---|---|---|---|
| Observed | 109 | 65 | 22 | 3 | 1 | 0 |
| Expected, Poisson(0.61) | 108.7 | 66.3 | 20.2 | 4.1 | 0.6 | 0.1 |

The expected values agree to the decimal with those Bortkiewicz printed and with Fisher's (1925; 2nd ed. 1928, §15, Table 4). [[chi-square-goodness-of-fit|The Chi-Square Goodness-of-Fit Test]] tests this fit, with the mean estimated from the data. The sample variance of the 200 counts, with divisor $n - 1$, is 0.6110, against the mean 0.6100: a ratio of 1.0016.

**Example (pooling units with different rates).** Suppose the fourteen corps had different rates of fatal kicks, and their counts were pooled as if they shared one rate. The pooled counts would then show more years with no deaths than a single Poisson distribution with the pooled mean, and a larger variance. Low-rate corps add zeros and high-rate corps add large counts. Both statements can be proved. For the zeros: with rates $\lambda_1, \ldots, \lambda_m$ and equally many years from each corps, the pooled probability of a year with no death is the average of the $e^{-\lambda_i}$. The arithmetic mean of positive numbers is at least their geometric mean, so

$$\frac{1}{m}\sum_{i=1}^{m} e^{-\lambda_i} \ \ge\ \Big(\prod_{i=1}^{m} e^{-\lambda_i}\Big)^{1/m} = e^{-\bar{\lambda}},$$

with equality only when all the rates are equal. The right side is the probability of zero under a single Poisson with the pooled mean $\bar{\lambda}$. For the variance, [[overdispersion-in-count-data|Overdispersion in Count Data]] shows that the pooled counts have variance $\bar{\lambda}$ plus the variance of the rates.

For all fourteen corps, the data show that pattern. The mean is 0.70 and the variance 0.7627, a ratio of 1.090. The expected counts under a single Poisson with mean 0.70 are 139.0, 97.3, 34.1, 7.9, 1.4 and 0.2, against observed counts of 144, 91, 32, 11 and 2. There are slightly more years with no deaths and with three or more than the model predicts. That is the signature of a rate that varies between the units being pooled, and it fits Bortkiewicz's reason for setting four corps aside.

### Bortkiewicz's own expected values

His own expected values for the fourteen-corps table (143.1, 92.1, 33.8, 8.9, 2.0 and 0.6) differ from ours. He says he treated it exactly as he had his two preceding examples. In those, each unit (a state, an industrial accident insurance association) received a Poisson distribution with its own mean, and the expected frequencies were added across units. His table of counts by corps and year is hard to read in the scan. A transcription of it (Siegrist, after Andrews and Herzberg, 1985) gives exactly his two frequency tables, so we can repeat that calculation. With each corps given its own mean over the 20 years, the expected numbers are 143.5, 91.7, 33.2, 9.0, 2.1 and 0.5. These are much closer to his printed values than the single-mean values are, though not identical. His method was probably of this kind; we cannot account for the remaining differences.

### Fisher's index of dispersion

Fisher (1925; 2nd ed. 1928, §16) gave the test, still used, of whether a ratio of variance to mean is too large for a Poisson model. For counts $x_1, \ldots, x_n$ with mean $\bar{x}$, the **index of dispersion** is

$$\chi^2 = \frac{\sum_{i=1}^{n}(x_i - \bar{x})^2}{\bar{x}} = \frac{(n - 1)s^2}{\bar{x}}.$$

For true Poisson samples it is distributed approximately as chi-square with $n - 1$ degrees of freedom. That statement is Fisher's and is cited, not proved here; he states it as a known result, after noting that for every Poisson series the variance equals the mean. The reasoning: if the counts are Poisson, $\bar{x}$ estimates the variance as well as the mean. The statistic is then the familiar sum of squared deviations divided by the variance. That sum has the chi-square distribution for normal data, as [[chi-squared-and-t-distributions|The Chi-Squared and t Distributions]] shows (the same article defines the chi-square distribution), and approximately so for Poisson counts that are not too small. The simulation at the end of this section tests the approximation for larger counts, of the size used in [[overdispersion-in-count-data|Overdispersion in Count Data]].

- Values far above $n - 1$ indicate more variation than the Poisson allows (**overdispersion**).
- Values far below it indicate less (**underdispersion**), as in a binomial with a large $p$ or counts more regular than chance.

The index is Pearson's chi-square statistic for a Poisson model with one common mean. Divided by its degrees of freedom, $n - 1$, it becomes $s^2/\bar{x}$, the estimate of the dispersion factor by which quasi-Poisson regression scales up the Poisson variance ([[overdispersion-and-quasi-likelihood|Overdispersion and Quasi-Likelihood]], Theorem 3, where the mean may also vary with predictors).

For the ten corps, $\chi^2 = 199.31$ on 199 degrees of freedom, with an upper-tail $p$-value of 0.48: no evidence against the Poisson. For all fourteen, $\chi^2 = 304.00$ on 279 degrees of freedom, $p = 0.15$. The excess variation is visible but not, with 280 small counts, statistically clear. With counts this small the chi-square distribution is only an approximation. The script therefore also simulated the statistic given the total number of deaths, with each death equally likely to fall in any corps-year (20,000 tables for each of 30 seeds). The share of tables with a statistic at least as large as the observed one had median 0.50 for the ten corps and 0.16 for the fourteen, against 0.48 and 0.15 from the chi-square distribution. The conclusions are the same. The simulation needs no value of $\lambda$ because the total is a sufficient statistic for it, as [[sufficient-statistics|Sufficient Statistics]] explains. [[likelihood-ratio-wald-and-score-tests|Likelihood Ratio, Wald and Score Tests]] tests the Guard corps and the XI corps against the rate 0.61 in its first worked problem.

Does the chi-square approximation hold for larger counts? The script drew 2,000 samples of 313 independent Poisson counts with mean 122.67, for each of 30 seeds. The test at the 5% level rejected in a share of samples with median 0.0495 (interquartile range 0.0475 to 0.0534), as it should.

Counts with mean 122.67 are the weekly cancer deaths of Iowa in [[overdispersion-in-count-data|Overdispersion in Count Data]]. That article applies the index of dispersion to weekly death counts from every state: cancer deaths fit the Poisson model, and deaths from all causes do not. It proves that a count whose rate varies has variance $\mu + \operatorname{Var}(\Lambda)$, the mean plus the variance of the rate, and derives the negative binomial distribution, with variance $\mu + \mu^2/k$, as a model for such counts. [[autocorrelation-and-stationarity|Autocorrelation and Stationarity]] checks the other assumption on the same two series, independence from week to week (section "Iowa's weekly deaths, measured"): the cancer counts are indistinguishable from independent noise, while the all-cause counts follow an annual cycle.

## The normal approximation

For large $\lambda$, the Poisson distribution is close to normal with mean $\lambda$ and standard deviation $\sqrt{\lambda}$. The reason, for a whole number $\lambda = n$: by the result on sums, a $\text{Poisson}(n)$ count has the distribution of a sum of $n$ independent $\text{Poisson}(1)$ counts, each with mean 1 and variance 1. [[central-limit-theorem|The central limit theorem]] applies to that sum, so the distribution function of $(X - n)/\sqrt{n}$ approaches the standard normal one as $n$ grows.

For $\lambda$ that is not a whole number, write $\lambda = n + r$ with $n$ a whole number and $0 \le r < 1$. By the result on sums, the count has the distribution of $X_n + R$, a $\text{Poisson}(n)$ count plus an independent $\text{Poisson}(r)$ count. Then

$$\frac{X - \lambda}{\sqrt{\lambda}} = \sqrt{\frac{n}{\lambda}}\cdot\frac{X_n - n}{\sqrt{n}} + \frac{R - r}{\sqrt{\lambda}}.$$

As $\lambda$ grows, the factor $\sqrt{n/\lambda}$ tends to 1. The last term converges in probability to 0, since by [[probability-inequalities|Chebyshev's inequality]] $P(\lvert R - r\rvert \ge \varepsilon\sqrt{\lambda}) \le r/(\varepsilon^2\lambda) \le 1/(\varepsilon^2\lambda)$. A factor that tends to 1 and an added term that tends to 0 in probability do not change a limit in distribution. That is Slutsky's theorem, which [[moment-generating-functions-and-slutskys-theorem|Moment Generating Functions and Slutsky's Theorem]] states, proves for a factor and cites for an added term. So the normal limit holds for every large $\lambda$, with that one step resting on the cited theorem. [[proof-of-the-central-limit-theorem|Convergence in Distribution and the Proof of the Central Limit Theorem]] proves the general form, with a factor and an added term together.

The skewness $1/\sqrt{\lambda}$ measures how far from normal the count still is.

**Example (a common misstatement).** "For $\lambda$ above about 10, a Poisson count is $N(\lambda, \sqrt{\lambda})$." Two things in the sentence need care. First, the notation: here the second argument is the standard deviation, $\sqrt{\lambda}$, while other sources write $N(\lambda, \lambda)$ with the variance; both describe the same curve, so it pays to see which convention a formula uses. Second, the threshold: the approximation is accurate in the center of the distribution, but the table below shows that it leaves the two tails unequal well beyond $\lambda = 10$.

**Example (which tail the normal approximation underestimates).** In every row of the table below, the normal approximation underestimates the upper tail of the Poisson count and overestimates the lower. That is the direction its right skew suggests, since the normal curve is symmetric. The script compared exact tail probabilities two standard deviations from the mean with the continuity-corrected normal approximation:

| $\lambda$ | Lower tail | Exact | Normal | Upper tail | Exact | Normal |
|---|---|---|---|---|---|---|
| 4 | $X \le 0$ | 0.0183 | 0.0401 | $X \ge 8$ | 0.0511 | 0.0401 |
| 25 | $X \le 15$ | 0.0223 | 0.0287 | $X \ge 35$ | 0.0338 | 0.0287 |
| 122.67 | $X \le 100$ | 0.0201 | 0.0227 | $X \ge 145$ | 0.0267 | 0.0244 |

The normal curve, being symmetric, puts equal probability in both tails. The Poisson puts more in the upper tail at every $\lambda$; even at $\lambda = 122.67$ the two tails differ by a third. This is why the exact Poisson limits of [[crude-rates-and-their-precision|Crude Rates and Their Precision]], built from the gamma distribution, are preferred for counts below about 100, and they are what NCHS uses, as that article documents from the NCHS report it cites.

## Worked problems

The three problems are posed on this article's own examples, not taken from the course text: the binomial limit with mean 0.7, Bortkiewicz's ten corps, and a process at 2 events per hour. The script named under "In Python" checks every number.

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

## Summary

| Quantity | Formula |
|---|---|
| pmf | $P(X = k) = e^{-\lambda}\lambda^k/k!$, $k = 0, 1, 2, \ldots$ |
| Mean and variance | both $\lambda$; standard deviation $\sqrt{\lambda}$ |
| Binomial limit | $\text{Bin}(n, \lambda/n) \to \text{Poisson}(\lambda)$ as $n \to \infty$ |
| Sums | independent $\text{Poisson}(\lambda) + \text{Poisson}(\mu) = \text{Poisson}(\lambda + \mu)$ |
| Poisson process | $N(t) \sim \text{Poisson}(\lambda t)$; waiting time $P(T > t) = e^{-\lambda t}$, mean $1/\lambda$ |
| Index of dispersion | $\sum (x_i - \bar{x})^2/\bar{x} \approx \chi^2_{n-1}$ under the Poisson |

## What we have learned

Counts of rare events in a large population follow the Poisson distribution, the limit of the binomial with $np = \lambda$ fixed. Its mean and variance are both $\lambda$, and independent Poisson counts add. Events at a constant rate in time give the same distribution, with memoryless exponential waiting times. Bortkiewicz's ten corps fit it from their mean of 0.61 alone. Fisher's index of dispersion tests whether a set of counts varies more than the model allows.

Many real counts do vary more. The next article, [[overdispersion-in-count-data|Overdispersion in Count Data]], tests the model on weekly death counts, proves that a varying rate adds its own variance to the mean, and derives the negative binomial distribution for such counts.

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

Every number in this article is computed by `tools/experiments/applied-statistics/poisson-distribution.py` in the site's repository, with the horse-kick tables loaded by `distdata.py` beside it. The same script holds the computations for [[overdispersion-in-count-data|Overdispersion in Count Data]].

## References

- Bortkiewicz, L. von (1898). *Das Gesetz der kleinen Zahlen*. B. G. Teubner, Leipzig. §12, pp. 23–25 (deaths from horse kicks in the Prussian army). Scan: https://archive.org/details/dasgesetzderklei00bortrich
- Fisher, R. A. (1925). *Statistical Methods for Research Workers*. Oliver and Boyd, Edinburgh. Read in the 2nd ed. (1928), §15 (Discontinuous distributions: the Poisson series, Table 4, Bortkiewicz's data) and §16 (Small samples of a Poisson series: the index of dispersion). Scan: https://archive.org/details/statisticalmethoe2fish
- Grinstead, C. M., and Snell, J. L. (1997). *Introduction to Probability* (2nd rev. ed.), §5.1 (the Poisson distribution as a limit of Bernoulli trials, and the process of occurrences in time) and §5.2 (the exponential density and its memoryless property). American Mathematical Society.
- Le Cam, L. (1960). An approximation theorem for the Poisson binomial distribution. *Pacific Journal of Mathematics*, 10(4), 1181–1197. Theorem 1 and Proposition 1, pp. 1183–1184 (the bound by twice the sum of the squared probabilities).
- NIST/SEMATECH. *e-Handbook of Statistical Methods*, §1.3.6.6.19 (Poisson distribution). National Institute of Standards and Technology. https://www.itl.nist.gov/div898/handbook/
- O'Connor, J. J., and Robertson, E. F. (2002). Siméon Denis Poisson. *MacTutor History of Mathematics Archive*, University of St Andrews. https://mathshistory.st-andrews.ac.uk/Biographies/Poisson/
- Siegrist, K. Prussian horse-kick data. *Random* (Probability, Mathematical Statistics, Stochastic Processes), after Andrews, D. F., and Herzberg, A. M. (1985), *Data*, Springer. https://www.randomservices.org/random/data/HorseKicks.html
