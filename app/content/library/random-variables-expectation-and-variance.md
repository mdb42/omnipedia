---
title: Random Variables, Expectation and Variance
summary: The language the theoretical distributions are written in. Random variables, probability mass functions and distribution functions, on the number of an adult's three blood pressure readings that are high; the expected value and the variance, with linearity of expectation, the variance of a sum with its covariances and the additivity of variances for independent variables proved; and conditional expectation, with the laws of total expectation and total variance proved. Worked problems on an adult's first two readings (a covariance of 0.1928), two patients drawn without replacement, the variance of the count split by age group, and zero covariance without independence.
tags: statistics, biostatistics, probability, random variables, probability mass function, cumulative distribution function, expectation, variance, covariance, independence, conditional expectation, law of total variance, NHANES
parent: theoretical-probability-distributions
---

A random variable assigns a number to each outcome of a random experiment. It is described by its distribution and summarized by its expected value $E[X] = \sum_x x\,p(x)$ and variance $\operatorname{Var}(X) = E[X^2] - \mu^2$. For discrete variables on a finite sample space the article proves that expectations add whatever the dependence; that the variance of a sum is the sum of the variances plus the covariances of every ordered pair, so variances add for independent variables; and the laws of total expectation and total variance, for a conditioning variable with finitely many values. On NHANES 2017 to 2018, the number of an adult's three blood pressure readings at 130 mm Hg or higher has mean 1.0677 and variance 1.8360, which splits into 1.4971 within age groups and 0.3389 between them.

After a participant in the National Health and Nutrition Examination Survey (NHANES) of 2017 to 2018 has rested for five minutes, the examiner takes three consecutive blood pressure readings. Pick one of the examined adults at random and count how many of the three readings are 130 mm Hg or higher. The count is 0, 1, 2 or 3, and which of them it is depends on who was picked. How can a number that depends on chance be described before it is observed? By its distribution, the list of its possible values with their probabilities, and by two summaries of that list: the expected value, which says where the distribution is centered, and the variance, which says how spread out it is. For this count they are 1.0677 and 1.8360.

A number determined by the outcome of a random experiment is called a random variable. This article is where the course defines random variables, expected values and variances. Later articles, from [[binomial-distribution|The Binomial Distribution]] and [[poisson-distribution|The Poisson Distribution]] to [[sampling-distribution-of-the-mean|The Sampling Distribution of the Mean]], use the rules proved here.

First we define random variables, probability mass functions and distribution functions. Then we define the expected value and the variance, and prove the rules for computing them, including the variance of a sum with its covariances. Finally we define conditional expectation and prove the laws of total expectation and total variance. Five worked problems at the end apply the rules, on NHANES data and on small exact examples. The article assumes [[rules-of-probability|The Rules of Probability]] and, for its last section, [[conditional-probability-and-total-probability|Conditional Probability and the Law of Total Probability]].

## Random variables

A **random variable** is a function that assigns a number to each outcome of a random experiment. Drawing one adult from NHANES is the experiment. The adult's body mass index, the number of household members, and an indicator that is 1 for obesity and 0 otherwise are all random variables defined on it. Random variables are written with capital letters, $X$, $Y$, $K$, and the values they take with lower-case letters.

A random variable is **discrete** when its possible values can be listed, usually as whole numbers: counts of events, of people, of positive tests. It is **continuous** when it can take any value in an interval, as a measurement such as blood pressure or height can, at least in principle. The two kinds need different mathematical tools: sums for discrete variables and integrals for continuous ones. This article treats discrete variables, and [[normal-distribution|The Normal Distribution]] treats continuous ones. [[random-variables-and-distribution-functions|Random Variables and Distribution Functions]] treats both kinds, and mixtures of the two, through the distribution function.

### The probability mass function

A first example comes from the way NHANES measures blood pressure. After the participant has rested quietly for five minutes, the examiner takes three consecutive readings (National Center for Health Statistics, 2020, BPX_J documentation). Of the 5,247 examined adults with at least one systolic reading, 4,730 have all three. Pick one of them at random and let $K$ be the number of the three readings that are 130 mm Hg or higher. $K$ takes the values 0, 1, 2 and 3. Its probabilities are the shares of adults with each count:

| $k$ | Adults | $P(K = k)$ | $F(k) = P(K \le k)$ |
|---|---|---|---|
| 0 | 2,778 | 0.5873 | 0.5873 |
| 1 | 269 | 0.0569 | 0.6442 |
| 2 | 268 | 0.0567 | 0.7008 |
| 3 | 1,415 | 0.2992 | 1.0000 |

The function $p(k) = P(K = k)$ is the **probability mass function** (pmf) of $K$. Every pmf has two properties, which follow directly from the axioms of [[rules-of-probability|The Rules of Probability]]. Each value is between 0 and 1. And the values add to 1, because the events $\{K = 0\}, \{K = 1\}, \ldots$ are mutually exclusive and together make up the whole sample space.

### The distribution function

The **cumulative distribution function** (CDF) of a random variable $X$ is

$$F(x) = P(X \le x),$$

defined for every real number $x$, not only the values $X$ takes. For a discrete variable it is the running total of the pmf, as in the last column above. Its graph is a staircase that jumps by $p(k)$ at each value $k$ and is flat between them.

Every CDF rises from 0 at the far left to 1 at the far right and never decreases. The reason is the monotonicity rule: the event $\{X \le a\}$ is contained in $\{X \le b\}$ when $a < b$. Probabilities of ranges come from differences: $P(a < X \le b) = F(b) - F(a)$. For $K$, $P(1 \le K \le 2) = F(2) - F(0) = 0.7008 - 0.5873 = 0.1135$, which agrees with $0.0569 + 0.0567$ up to rounding. [[probability-distributions|Probability Distributions in SciPy]] shows how `scipy.stats` evaluates these functions for the named distributions: `pmf` for the pmf, `cdf` for the distribution function and `sf` for $1 - F(x)$.

The same table could have come from a model rather than from counting. That is the point of a theoretical distribution: a formula for $p(k)$, with one or two parameters, that describes many different situations at once. Before building one, we need the two numbers that summarize any distribution.

## Expectation and variance

### The expected value

The **expected value**, or mean, of a discrete random variable is the average of its values weighted by their probabilities:

$$E[X] = \mu = \sum_x x\, p(x).$$

For $K$,

$$E[K] = 0(0.5873) + 1(0.0569) + 2(0.0567) + 3(0.2992) = 1.0677,$$

computed with the unrounded shares (the rounded ones give 1.0679).

When the probabilities are shares of a finite population, as here, $E[K]$ is simply the population mean of $K$: the average adult has 1.0677 of three readings at or above 130. In the relative-frequency view of [[rules-of-probability|The Rules of Probability]], it is the value the average of many independent draws of $K$ settles toward.

**Example (an expected value that cannot occur).** The expected value 1.0677 is a long-run average, not a typical value: no adult can have 1.0677 high readings. The most common value of $K$ is 0, and 1 is one of the rarest. The expected value is the balance point of the distribution, and it need not be a value the variable can take.

Three rules for expected values are used constantly. For constants $a$ and $b$, a function $g$, and random variables $X$ and $Y$ on the same experiment,

$$E[aX + b] = aE[X] + b, \qquad E[X + Y] = E[X] + E[Y], \qquad E[g(X)] = \sum_x g(x)\,p(x).$$

The idea of the proof is that an expected value can be computed outcome by outcome, and sums can then be split term by term.

*Proof.* Take a finite sample space with outcomes $\omega$ of probability $P(\omega)$. First, the expected value of any random variable $Z$ can be computed outcome by outcome. Group the outcomes by the value $Z$ gives them. The outcomes with $Z(\omega) = z$ make up the event $\{Z = z\}$, whose probability is $p(z)$, so

$$\sum_\omega Z(\omega) P(\omega) = \sum_z \; \sum_{\omega :\, Z(\omega) = z} z\,P(\omega) = \sum_z z\,p(z) = E[Z].$$

Apply this to $Z = X + Y$:

$$E[X + Y] = \sum_\omega \big(X(\omega) + Y(\omega)\big) P(\omega) = \sum_\omega X(\omega) P(\omega) + \sum_\omega Y(\omega) P(\omega) = E[X] + E[Y].$$

Apply it to $Z = aX + b$:

$$E[aX + b] = \sum_\omega \big(aX(\omega) + b\big)P(\omega) = a\sum_\omega X(\omega)P(\omega) + b\sum_\omega P(\omega) = aE[X] + b,$$

since the probabilities add to 1. Apply it to $Z = g(X)$, and this time group the outcomes by the value of $X$:

$$E[g(X)] = \sum_\omega g\big(X(\omega)\big)P(\omega) = \sum_x \; \sum_{\omega :\, X(\omega) = x} g(x)\,P(\omega) = \sum_x g(x)\,p(x). \qquad \square$$

The second rule, **linearity**, needs no independence. The expected value of a sum is the sum of the expected values, whatever the relation between the terms. Applied repeatedly, it gives $E[X_1 + \cdots + X_n] = E[X_1] + \cdots + E[X_n]$ for any number of terms. The proof above is for a finite sample space. The same results hold for infinite sample spaces whenever the sums converge; that extension is not proved here and is cited from Grinstead and Snell (1997, §6.1). [[expectation-variance-and-covariance|Expectation, Variance and Covariance]] proves linearity for every pair of random variables with finite means, discrete or not (its Theorem 3).

### The variance

The mean says where a distribution is centered. How spread out is it? The **variance** is the expected squared distance from the mean,

$$\operatorname{Var}(X) = \sigma^2 = E\big[(X - \mu)^2\big] = \sum_x (x - \mu)^2 p(x),$$

and the **standard deviation** $\sigma$ is its square root, in the units of $X$. Expanding the square and using linearity gives the computing formula

$$\operatorname{Var}(X) = E[X^2] - 2\mu E[X] + \mu^2 = E[X^2] - \mu^2.$$

For $K$, $E[K^2] = 1(0.0569) + 4(0.0567) + 9(0.2992) = 2.9759$ from the unrounded shares. So $\operatorname{Var}(K) = 2.9759 - 1.0677^2 = 1.8360$, and the standard deviation is 1.3550. These are the population variance and standard deviation of [[measures-of-center-and-spread|Measures of Center and Spread]], with divisor $N$, written for a distribution rather than a list of values.

Adding a constant shifts a distribution without changing its spread. Multiplying by $a$ multiplies distances from the mean by $|a|$:

$$\operatorname{Var}(aX + b) = E\big[(aX + b - a\mu - b)^2\big] = a^2 \operatorname{Var}(X).$$

For sums, independence matters. Two discrete random variables are **independent** when $P(X = x, Y = y) = P(X = x)\,P(Y = y)$ for all values $x$ and $y$. In words, every event about $X$ is independent, in the sense of [[rules-of-probability|The Rules of Probability]], of every event about $Y$. For independent variables the expected value of a product factors. Grouping the outcomes by the pair of values $(X(\omega), Y(\omega))$, exactly as in the proof of the third rule, gives $E[XY] = \sum_{x,y} xy\,P(X = x, Y = y)$, and independence factors each term:

$$E[XY] = \sum_{x, y} xy\, P(X = x)P(Y = y) = \Big(\sum_x x\, P(X = x)\Big)\Big(\sum_y y\, P(Y = y)\Big) = E[X]\,E[Y].$$

Now expand the variance of a sum, writing $\mu_X$ and $\mu_Y$ for the means:

$$\operatorname{Var}(X + Y) = E\big[\big((X - \mu_X) + (Y - \mu_Y)\big)^2\big] = \operatorname{Var}(X) + \operatorname{Var}(Y) + 2E\big[(X - \mu_X)(Y - \mu_Y)\big].$$

The last expectation is the **covariance** of $X$ and $Y$, written $\operatorname{Cov}(X, Y)$. By linearity,

$$\operatorname{Cov}(X, Y) = E[XY] - \mu_X E[Y] - \mu_Y E[X] + \mu_X\mu_Y = E[XY] - \mu_X \mu_Y,$$

which is zero for independent variables, by the product rule just shown. So

$$\operatorname{Var}(X + Y) = \operatorname{Var}(X) + \operatorname{Var}(Y) \quad \text{for independent } X, Y.$$

The same expansion works for any number of terms. Write $\mu_i$ for the mean of $X_i$. The mean of the sum is $\sum \mu_i$, and squaring the sum of the $n$ deviations $X_i - \mu_i$ gives $n$ squares and a product for every ordered pair of different indices:

$$\operatorname{Var}\Big(\sum_{i=1}^n X_i\Big) = E\Big[\Big(\sum_{i=1}^n (X_i - \mu_i)\Big)^2\Big] = \sum_{i=1}^n \operatorname{Var}(X_i) + \sum_{i \ne j} \operatorname{Cov}(X_i, X_j).$$

This holds with or without independence. If every pair $X_i, X_j$ is independent, every covariance is zero, and the variance of the sum is the sum of the variances (Grinstead and Snell, 1997, §6.2). Unlike linearity of expectation, this rule fails for dependent variables, whose covariances need not vanish. That failure is the subject of the last section of [[binomial-distribution|The Binomial Distribution]].

**Example (the variance of a difference).** For independent $X$ and $Y$, the variance of the difference $X - Y$ is $\operatorname{Var}(X) + \operatorname{Var}(Y)$, not the difference of the variances. Write $X - Y = X + (-1)Y$. The variables $X$ and $-Y$ are independent, because $P(X = x, -Y = y) = P(X = x, Y = -y) = P(X = x)P(-Y = y)$, and $\operatorname{Var}(-Y) = (-1)^2\operatorname{Var}(Y)$. Subtracting a variable adds its uncertainty, just as adding one does.

## Conditional expectation and the laws of total expectation and variance

The rules so far concern one distribution at a time. Some random experiments run in two stages: the first fixes a probability, and the second draws with it. [[binomial-distribution|The Binomial Distribution]] has one, in which a survey location is chosen at random and adults are then drawn from it. The two laws proved in this section are the tools for such experiments.

Let $P$ be a random variable with finitely many values $q$. In the two-stage experiment it is the probability fixed by the first stage. The **conditional expectation** of a variable $W$ given $P = q$ is its expected value under the conditional probabilities of [[conditional-probability-and-total-probability|Conditional Probability and the Law of Total Probability]]:

$$E[W \mid P = q] = \sum_w w\,P(W = w \mid P = q).$$

Written $E[W \mid P]$, it is a function of $P$ and so a random variable itself. The conditional variance is the variance of the conditional distribution, $\operatorname{Var}(W \mid P = q) = \sum_w (w - E[W \mid P = q])^2\,P(W = w \mid P = q)$. The computing formula applies to it as to any distribution, so $\operatorname{Var}(W \mid P) = E[W^2 \mid P] - (E[W \mid P])^2$. Two general facts are needed.

*The law of total expectation:* $E[W] = E\big[E[W \mid P]\big]$. Averaging the conditional expectations over the values of $P$,

$$E\big[E[W \mid P]\big] = \sum_q P(P = q) \sum_w w\,P(W = w \mid P = q) = \sum_w w \sum_q P(W = w,\ P = q) = \sum_w w\,P(W = w) = E[W],$$

by the multiplication rule and then the law of total probability.

*The **law of total variance**:* $\operatorname{Var}(X) = E[\operatorname{Var}(X \mid P)] + \operatorname{Var}(E[X \mid P])$. Apply the law of total expectation to $X^2$ and to $X$:

$$E[X^2] = E\big[E[X^2 \mid P]\big] = E\big[\operatorname{Var}(X \mid P)\big] + E\big[(E[X \mid P])^2\big], \qquad (E[X])^2 = \big(E\big[E[X \mid P]\big]\big)^2.$$

Subtracting the second from the first,

$$\operatorname{Var}(X) = E\big[\operatorname{Var}(X \mid P)\big] + \Big\{E\big[(E[X \mid P])^2\big] - \big(E\big[E[X \mid P]\big]\big)^2\Big\} = E\big[\operatorname{Var}(X \mid P)\big] + \operatorname{Var}\big(E[X \mid P]\big),$$

since the expression in braces is the variance of the random variable $E[X \mid P]$. $\square$

[[binomial-distribution|The Binomial Distribution]] applies both laws to a count drawn from one survey location, where they give the design effect of sampling in clusters. [[overdispersion-in-count-data|Overdispersion in Count Data]] applies the law of total variance to a Poisson count whose rate varies. [[conditional-expectation|Conditional Expectation and the Laws of Total Expectation and Variance]] proves both laws without the restriction to finitely many values: for a discrete conditioning variable with any number of values, and for one with a density.

## Worked problems

None of these problems is from the course text. Problems 1, 2 and 4 are posed here on this article's NHANES blood pressure readings, and Problems 3 and 5 on small constructed examples with exact fractions. The script `tools/experiments/applied-statistics/random-variables-expectation-and-variance.py` in the site's repository checks every number in this section. Decimals are rounded from unrounded values, to four places unless more or fewer are shown.

**Problem 1 (two readings, from a table of counts).** *The 4,730 adults with all three readings are classified by their first and second readings:*

| | Second at or above 130 | Second below 130 | Total |
|---|---|---|---|
| First at or above 130 | 1,525 | 172 | 1,697 |
| First below 130 | 184 | 2,849 | 3,033 |
| Total | 1,709 | 3,021 | 4,730 |

*One of these adults is picked at random, and $S$ is the number of the first two readings that are 130 mm Hg or higher. (a) Find the probability mass function and the distribution function of $S$. (b) Find $P(S \ge 1)$ and $F(1.5)$ from the distribution function. (c) Find the expected value and the variance of $S$, the variance both by its definition and by the computing formula. (d) Find the expected value and the variance of the number of the two readings that are below 130.*

*Solution.* (a) $S = 0$ for the 2,849 adults with neither reading at or above 130. $S = 1$ for the $172 + 184 = 356$ adults with exactly one. $S = 2$ for the 1,525 with both. Every adult is equally likely to be picked, so each probability is a share of the 4,730:

| $s$ | Adults | $p(s) = P(S = s)$ | $F(s) = P(S \le s)$ |
|---|---|---|---|
| 0 | 2,849 | 0.6023 | 0.6023 |
| 1 | 356 | 0.0753 | 0.6776 |
| 2 | 1,525 | 0.3224 | 1.0000 |

The three probabilities are between 0 and 1 and add to 1, as a pmf must. The distribution function is defined for every real $x$. It is 0 for $x < 0$, 0.6023 for $0 \le x < 1$, 0.6776 for $1 \le x < 2$, and 1 for $x \ge 2$.

(b) The event $S \ge 1$ is the complement of $S \le 0$, so $P(S \ge 1) = 1 - F(0) = 1 - 0.6023 = 0.3977$. For $F(1.5)$: $S$ takes no value between 1 and 1.5, so the event $S \le 1.5$ is the event $S \le 1$, and $F(1.5) = F(1) = 0.6776$.

(c) By the definition of the expected value,

$$E[S] = 0\cdot\frac{2{,}849}{4{,}730} + 1\cdot\frac{356}{4{,}730} + 2\cdot\frac{1{,}525}{4{,}730} = \frac{3{,}406}{4{,}730} = 0.7201.$$

For the computing formula we need $E[S^2]$, which the rule $E[g(X)] = \sum g(x)p(x)$ gives with $g(s) = s^2$:

$$E[S^2] = 0\cdot\frac{2{,}849}{4{,}730} + 1\cdot\frac{356}{4{,}730} + 4\cdot\frac{1{,}525}{4{,}730} = \frac{6{,}456}{4{,}730} = 1.3649.$$

So $\operatorname{Var}(S) = E[S^2] - \mu^2 = 1.3649 - 0.7201^2 = 1.3649 - 0.5185 = 0.8464$. By the definition, the squared distances of 0, 1 and 2 from the mean 0.7201 are 0.5185, 0.0784 and 1.6382, and

$$\operatorname{Var}(S) = 0.5185(0.6023) + 0.0784(0.0753) + 1.6382(0.3224) = 0.3123 + 0.0059 + 0.5282 = 0.8464,$$

the same number. The standard deviation is $\sqrt{0.8464} = 0.9200$ readings.

(d) The number of the two readings below 130 is $2 - S$, which has the form $aS + b$ with $a = -1$ and $b = 2$. So $E[2 - S] = 2 - E[S] = 2 - 0.7201 = 1.2799$, and $\operatorname{Var}(2 - S) = (-1)^2\operatorname{Var}(S) = 0.8464$. Counting the low readings instead of the high ones moves the mean and leaves the spread as it was.

**Problem 2 (the variance of a sum with a positive covariance).** *In Problem 1, let $Y_1$ be 1 if the adult's first reading is at or above 130 and 0 otherwise, and $Y_2$ the same for the second reading, so that $S = Y_1 + Y_2$. (a) Find $E[Y_1]$ and $E[Y_2]$ and confirm that they add to $E[S]$. (b) Find $\operatorname{Cov}(Y_1, Y_2)$. Are $Y_1$ and $Y_2$ independent? (c) Find $\operatorname{Var}(S)$ from the formula for the variance of a sum, and compare it with the value independence would give.*

*Solution.* (a) A variable that takes only the values 0 and 1 has expected value $0 \cdot P(Y = 0) + 1 \cdot P(Y = 1) = P(Y = 1)$. From the margins of the table,

$$E[Y_1] = \frac{1{,}697}{4{,}730} = 0.3588, \qquad E[Y_2] = \frac{1{,}709}{4{,}730} = 0.3613.$$

Their sum is $0.3588 + 0.3613 = 0.7201 = E[S]$, as linearity requires. Linearity asks nothing about how the two readings are related.

(b) The product $Y_1Y_2$ is 1 when both readings are at or above 130 and 0 otherwise, so $E[Y_1Y_2] = 1{,}525/4{,}730 = 0.3224$. Then

$$\operatorname{Cov}(Y_1, Y_2) = E[Y_1Y_2] - E[Y_1]\,E[Y_2] = 0.3224 - 0.3588 \times 0.3613 = 0.3224 - 0.1296 = 0.1928.$$

The covariance is positive: an adult whose first reading is high is more likely than others to have a high second reading. Of the 1,697 adults with a high first reading, 1,525 have a high second one, a share of 0.8986; of the 3,033 others, 184 do, a share of 0.0607. The two variables are not independent. Independence requires $P(Y_1 = 1, Y_2 = 1) = P(Y_1 = 1)P(Y_2 = 1) = 0.1296$, and the actual probability is 0.3224. (A covariance other than zero is by itself enough to rule independence out, since independent variables have covariance zero.)

(c) For a variable with values 0 and 1, $Y^2 = Y$, so $E[Y^2] = E[Y] = p$ and the computing formula gives $\operatorname{Var}(Y) = p - p^2 = p(1 - p)$. Hence

$$\operatorname{Var}(Y_1) = 0.3588 \times 0.6412 = 0.2301, \qquad \operatorname{Var}(Y_2) = 0.3613 \times 0.6387 = 0.2308.$$

Two variables have two ordered pairs of different indices, $(1, 2)$ and $(2, 1)$, each with covariance 0.1928. So

$$\operatorname{Var}(S) = \operatorname{Var}(Y_1) + \operatorname{Var}(Y_2) + 2\operatorname{Cov}(Y_1, Y_2) = 0.4608 + 0.3856 = 0.8464,$$

which is the variance found from the pmf of $S$ in Problem 1. (The two variances add to 0.4608 before rounding; the rounded values add to 0.4609.) If the readings were independent the variance would be 0.4608. The actual variance is 1.84 times that, and the whole excess is the covariance term.

**Problem 3 (the variance of a sum with a negative covariance).** *A ward has five patients, two of whom have hypertension. Two of the five are chosen at random, one after the other, without replacement. Let $X_1$ be 1 if the first patient chosen has hypertension and 0 otherwise, and $X_2$ the same for the second. (a) Find the joint probabilities of $X_1$ and $X_2$. (b) Find $\operatorname{Cov}(X_1, X_2)$. (c) Find the variance of $T = X_1 + X_2$, the number of the two with hypertension, from the formula for the variance of a sum and again from the pmf of $T$. (d) Find $\operatorname{Var}(X_1 - X_2)$.*

*Solution.* (a) By the multiplication rule of [[conditional-probability-and-total-probability|Conditional Probability and the Law of Total Probability]], the probability of a pair of results is the probability of the first times the conditional probability of the second. After one patient with hypertension is removed, 1 of the remaining 4 has hypertension; after one without is removed, 2 of the remaining 4 do.

$$P(X_1 = 1, X_2 = 1) = \frac{2}{5}\cdot\frac{1}{4} = \frac{1}{10}, \qquad P(X_1 = 1, X_2 = 0) = \frac{2}{5}\cdot\frac{3}{4} = \frac{3}{10},$$

$$P(X_1 = 0, X_2 = 1) = \frac{3}{5}\cdot\frac{2}{4} = \frac{3}{10}, \qquad P(X_1 = 0, X_2 = 0) = \frac{3}{5}\cdot\frac{2}{4} = \frac{3}{10}.$$

The four probabilities add to 1.

(b) Adding the joint probabilities over the other variable, $P(X_1 = 1) = \frac{1}{10} + \frac{3}{10} = \frac{2}{5}$ and $P(X_2 = 1) = \frac{1}{10} + \frac{3}{10} = \frac{2}{5}$. The second patient is as likely to have hypertension as the first. As in Problem 2, $E[X_1] = E[X_2] = \frac{2}{5}$, and $E[X_1X_2] = P(X_1 = 1, X_2 = 1) = \frac{1}{10}$. So

$$\operatorname{Cov}(X_1, X_2) = \frac{1}{10} - \frac{2}{5}\cdot\frac{2}{5} = \frac{1}{10} - \frac{4}{25} = \frac{5}{50} - \frac{8}{50} = -\frac{3}{50}.$$

The covariance is negative. Choosing a patient with hypertension first leaves fewer of them for the second choice.

(c) Each indicator has variance $p(1 - p) = \frac{2}{5}\cdot\frac{3}{5} = \frac{6}{25}$. By the formula,

$$\operatorname{Var}(T) = \frac{6}{25} + \frac{6}{25} + 2\Big(-\frac{3}{50}\Big) = \frac{12}{25} - \frac{3}{25} = \frac{9}{25}.$$

Now directly. $T = 0$ with probability $\frac{3}{10}$, $T = 1$ with probability $\frac{3}{10} + \frac{3}{10} = \frac{3}{5}$, and $T = 2$ with probability $\frac{1}{10}$. So $E[T] = \frac{3}{5} + 2\cdot\frac{1}{10} = \frac{4}{5}$, which is also $\frac{2}{5} + \frac{2}{5}$ by linearity, and $E[T^2] = \frac{3}{5} + 4\cdot\frac{1}{10} = 1$. Then

$$\operatorname{Var}(T) = 1 - \Big(\frac{4}{5}\Big)^2 = 1 - \frac{16}{25} = \frac{9}{25},$$

in agreement. Two choices with replacement would be independent and give $\frac{12}{25}$. Sampling without replacement makes the count less variable, and the covariance term measures by how much.

(d) Write $X_1 - X_2 = X_1 + (-X_2)$. The variance of $-X_2$ is $(-1)^2\operatorname{Var}(X_2) = \frac{6}{25}$. The covariance changes sign, by linearity:

$$\operatorname{Cov}(X_1, -X_2) = E[-X_1X_2] - E[X_1]\,E[-X_2] = -E[X_1X_2] + E[X_1]\,E[X_2] = -\operatorname{Cov}(X_1, X_2) = \frac{3}{50}.$$

So

$$\operatorname{Var}(X_1 - X_2) = \frac{6}{25} + \frac{6}{25} + 2\cdot\frac{3}{50} = \frac{15}{25} = \frac{3}{5}.$$

The check from the distribution: $X_1 - X_2$ is $1$ with probability $\frac{3}{10}$, $-1$ with probability $\frac{3}{10}$, and 0 with probability $\frac{1}{10} + \frac{3}{10} = \frac{2}{5}$. Its mean is 0 and its variance is $E[(X_1 - X_2)^2] = \frac{3}{10} + \frac{3}{10} = \frac{3}{5}$. For independent variables the sum and the difference have the same variance, $\frac{12}{25}$ here. A negative covariance lowers the variance of the sum to $\frac{9}{25}$ and raises that of the difference to $\frac{3}{5}$.

**Problem 4 (total expectation and total variance by age group).** *The 4,730 adults fall into three age groups. The table gives the number of adults in each group with $K = 0, 1, 2, 3$ readings at or above 130:*

| Age group | Adults | $K = 0$ | $K = 1$ | $K = 2$ | $K = 3$ |
|---|---|---|---|---|---|
| 18 to 39 | 1,611 | 1,366 | 65 | 46 | 134 |
| 40 to 59 | 1,412 | 817 | 80 | 100 | 415 |
| 60 and over | 1,707 | 595 | 124 | 122 | 866 |

*Let $G$ be the age group of the adult picked. (a) Find the distribution of $G$, and $E[K \mid G = g]$ and $\operatorname{Var}(K \mid G = g)$ for each group $g$. (b) Recover $E[K]$ by the law of total expectation. (c) Split $\operatorname{Var}(K)$ into its two parts by the law of total variance.*

*Solution.* Picking one adult at random can be read as an experiment in two stages. The first stage fixes the age group, and the second picks an adult within it. The variable $G$ plays the part that $P$ plays in the statements of the two laws: a variable with finitely many values, fixed by the first stage. The substitution is allowed because the proofs use only that the conditioning variable takes finitely many values, each with positive probability. Nothing in them uses that its values are probabilities. Code the groups 1, 2 and 3 in the order of the table.

(a) $P(G = g)$ is the group's share of the 4,730 adults. Given $G = g$, the conditional probability of $K = k$ is $P(K = k, G = g)/P(G = g)$, the share of the adults of group $g$ who have $K = k$. So the conditional expectation is the mean of $K$ within the group. For the youngest group,

$$E[K \mid G = 1] = \frac{0(1{,}366) + 1(65) + 2(46) + 3(134)}{1{,}611} = \frac{559}{1{,}611} = 0.3470,$$

$$E[K^2 \mid G = 1] = \frac{1(65) + 4(46) + 9(134)}{1{,}611} = \frac{1{,}455}{1{,}611} = 0.9032,$$

and the computing formula gives $\operatorname{Var}(K \mid G = 1) = 0.9032 - 0.3470^2 = 0.9032 - 0.1204 = 0.7828$. The same steps for each group give the conditional expectations,

| $g$ | $P(G = g)$ | $\sum k \times$ adults | $E[K \mid G = g]$ |
|---|---|---|---|
| 1 | 0.3406 | 559 | 0.3470 |
| 2 | 0.2985 | 1,525 | 1.0800 |
| 3 | 0.3609 | 2,966 | 1.7376 |

and the conditional variances:

| $g$ | $\sum k^2 \times$ adults | $E[K^2 \mid G = g]$ | $(E[K \mid G = g])^2$ | $\operatorname{Var}(K \mid G = g)$ |
|---|---|---|---|---|
| 1 | 1,455 | 0.9032 | 0.1204 | 0.7828 |
| 2 | 4,215 | 2.9851 | 1.1665 | 1.8187 |
| 3 | 8,406 | 4.9244 | 3.0191 | 1.9053 |

(b) The law of total expectation averages the conditional expectations with the probabilities of the groups:

$$E\big[E[K \mid G]\big] = 0.3406(0.3470) + 0.2985(1.0800) + 0.3609(1.7376) = 0.1182 + 0.3224 + 0.6271 = 1.0677.$$

That is $E[K]$ as computed from the pmf of $K$ at the start of this article.

(c) The first part of the law of total variance is the average of the conditional variances, the variation within the groups:

$$E\big[\operatorname{Var}(K \mid G)\big] = 0.3406(0.7828) + 0.2985(1.8187) + 0.3609(1.9053) = 0.2666 + 0.5429 + 0.6876 = 1.4971.$$

The second part is the variance of the conditional expectation, the variation between the groups. $E[K \mid G]$ is a random variable that takes the values 0.3470, 1.0800 and 1.7376 with probabilities 0.3406, 0.2985 and 0.3609. Its mean is 1.0677, by part (b). Its values differ from that mean by $-0.7207$, $0.0124$ and $0.6699$, with squares 0.5194, 0.000153 and 0.4488, so

$$\operatorname{Var}\big(E[K \mid G]\big) = 0.3406(0.5194) + 0.2985(0.000153) + 0.3609(0.4488) = 0.1769 + 0.0000 + 0.1620 = 0.3389.$$

The middle group's mean is so close to the overall mean that it contributes 0.00005, nothing to four places.

The two parts add to $1.4971 + 0.3389 = 1.8360$, which is $\operatorname{Var}(K)$ as computed from the pmf of $K$. The script repeats the computation with exact fractions and finds $E[\operatorname{Var}(K \mid G)] + \operatorname{Var}(E[K \mid G]) = \operatorname{Var}(K)$ with no rounding error, as the law requires. Differences between the age groups account for 0.3389 of the variance, or 18.5% of it. The other 1.4971 is variation among adults of the same age group.

**Problem 5 (zero covariance without independence).** *Let $X$ take the values $-1$, $0$ and $1$ with probability $\frac{1}{3}$ each, and let $Y = X^2$. (a) Find $\operatorname{Cov}(X, Y)$. (b) Are $X$ and $Y$ independent? (c) Does $\operatorname{Var}(X + Y) = \operatorname{Var}(X) + \operatorname{Var}(Y)$ hold?*

*Solution.* (a) $E[X] = \frac{1}{3}(-1 + 0 + 1) = 0$. The product is $XY = X^3$, which equals $X$ for each of the three values, so $E[XY] = 0$. Hence $\operatorname{Cov}(X, Y) = E[XY] - E[X]\,E[Y] = 0 - 0 \cdot E[Y] = 0$.

(b) No. $Y$ is 0 when $X = 0$ and 1 otherwise, so $P(Y = 0) = \frac{1}{3}$ and $P(Y = 1) = \frac{2}{3}$. The event $\{X = 0, Y = 0\}$ is the event $\{X = 0\}$, with probability $\frac{1}{3}$. Independence would require $P(X = 0)\,P(Y = 0) = \frac{1}{3}\cdot\frac{1}{3} = \frac{1}{9}$. The two differ, so $X$ and $Y$ are dependent. In fact $Y$ is completely determined by $X$.

(c) Yes. $\operatorname{Var}(X) = E[X^2] - 0^2 = \frac{2}{3}$. Since $Y$ takes the values 0 and 1, $\operatorname{Var}(Y) = \frac{2}{3}\cdot\frac{1}{3} = \frac{2}{9}$, as in Problem 2. The sum $X + Y$ is $0$ when $X = -1$, $0$ when $X = 0$ and $2$ when $X = 1$. So it is 0 with probability $\frac{2}{3}$ and 2 with probability $\frac{1}{3}$, with mean $\frac{2}{3}$ and $E[(X + Y)^2] = \frac{4}{3}$. Then

$$\operatorname{Var}(X + Y) = \frac{4}{3} - \Big(\frac{2}{3}\Big)^2 = \frac{4}{3} - \frac{4}{9} = \frac{8}{9} = \frac{2}{3} + \frac{2}{9}.$$

The complete answer has two halves. Independence implies zero covariance, as this article proves, but zero covariance does not imply independence: here the covariance is 0 and one variable is a function of the other. And the additivity of variances needs only that the covariances vanish, because the formula for the variance of a sum contains nothing else. Covariance measures one kind of dependence only, linear association: the tendency of the two variables to lie above their means together, or on opposite sides of them. Here a large $Y$ goes with $X = 1$ and with $X = -1$ equally, and the two cancel.

## Summary

| Quantity | Formula |
|---|---|
| pmf and CDF | $p(x) = P(X = x)$; $F(x) = P(X \le x) = \sum_{k \le x} p(k)$ |
| Expected value | $E[X] = \sum_x x\,p(x)$; $E[aX + b] = aE[X] + b$; $E[X + Y] = E[X] + E[Y]$ |
| Variance | $\operatorname{Var}(X) = E[(X - \mu)^2] = E[X^2] - \mu^2$; $\operatorname{Var}(aX + b) = a^2\operatorname{Var}(X)$ |
| Independent sums | $\operatorname{Var}(X + Y) = \operatorname{Var}(X) + \operatorname{Var}(Y)$ |
| Sum of any variables | $\operatorname{Var}\big(\sum X_i\big) = \sum \operatorname{Var}(X_i) + \sum_{i \ne j} \operatorname{Cov}(X_i, X_j)$ |
| Total expectation and variance | $E[W] = E\big[E[W \mid P]\big]$; $\operatorname{Var}(X) = E[\operatorname{Var}(X \mid P)] + \operatorname{Var}(E[X \mid P])$ |

## What we have learned

A random variable is described by its distribution, and summarized by its expected value and its variance: for the number of an adult's three readings at or above 130 mm Hg, 1.0677 and 1.8360. Expectations add whatever the dependence; variances add only for independent variables. The variance of a sum is the sum of the variances plus the covariances of every ordered pair, and the laws of total expectation and total variance split a two-stage experiment into its stages. The worked problems put numbers on each rule: a covariance of 0.1928 between an adult's first two readings, a covariance of $-\frac{3}{50}$ between two draws without replacement, a variance of 1.8360 split into 1.4971 within age groups and 0.3389 between them, and a pair of dependent variables whose covariance is zero.

The next article, [[binomial-distribution|The Binomial Distribution]], builds the first theoretical distribution on these rules: the number of successes in a fixed number of independent trials. It then uses the covariances and the law of total variance to measure what happens when the trials are not independent.

The numbers in this article are computed by `tools/experiments/applied-statistics/binomial-distribution.py` in the site's repository (its Part 1 and the checks under "Reference pass"), from the NHANES files loaded by `descdata.py`. The numbers of the worked problems are computed and checked by `random-variables-expectation-and-variance.py` in the same directory.

## References

- Grinstead, C. M., and Snell, J. L. (1997). *Introduction to Probability* (2nd rev. ed.), §6.1 (expected value) and §6.2 (variance). American Mathematical Society.
- National Center for Health Statistics (2020). *National Health and Nutrition Examination Survey 2017–2018*: BPX_J (three consecutive readings after five minutes' rest) data file and documentation. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2017
