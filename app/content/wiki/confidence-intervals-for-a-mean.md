---
title: Confidence Intervals for a Mean: z and t
summary: The interval for a population mean when the standard deviation is known (z) and when it must be estimated from the sample (t). Why substituting s for sigma breaks the z interval for small samples, Student's 1908 solution, the chi-squared and t distributions defined and their densities derived, a full proof by an orthogonal rotation that the scaled variance of a normal sample is chi-squared with n - 1 degrees of freedom and independent of the sample mean, why the divisor is n - 1, Student's own sleep-drug data worked by hand, and how well the t interval holds up for skewed populations. Worked problems on gestational ages, samples of two and three, and an interval for the standard deviation.
tags: statistics, biostatistics, confidence intervals, t distribution, chi-squared distribution, Student, degrees of freedom
topic: confidence-intervals
---

In a small trial of two sleeping drugs, ten patients slept an average of 1.58 hours more on the second drug than on the first. How sure can we be that the second drug really helps, and by how much? A confidence interval would answer that. But the interval we have so far needs the population standard deviation, and nobody knows the standard deviation of extra sleep in a population of such patients. In most studies, nobody knows it for anything.

[[confidence-intervals-and-coverage|Confidence Intervals and Coverage]] built the interval

$$\bar{x} \pm z_{1-\alpha/2}\frac{\sigma}{\sqrt{n}}$$

for a population mean $\mu$, and showed by simulation that it contains $\mu$ in the stated share of samples. It assumed the population standard deviation $\sigma$ was known. The obvious repair is to use the sample standard deviation $s$ in its place. This article asks whether that repair works, and what to do when it does not.

First we measure how badly the plain substitution fails: for small samples, a "95%" interval can cover as little as 81% of the time. Then we follow William Sealy Gosset, writing as "Student" (1908), to the repair: a new critical value from the $t$ distribution, which we derive from three facts about normal samples. All three are proved here, by rotating the sample in $n$-dimensional space. Along the way we see why the sample variance divides by $n - 1$. We then work the interval by hand on the ten sleep patients, whose data Student himself used. Finally we test how well the $t$ interval holds up when the population is not normal.

This article is where the course defines the chi-squared and $t$ distributions. Later articles that use them, such as [[two-sample-t-test|The Two-Sample t-Test]] and [[one-way-anova|One-Way Analysis of Variance]], build on the facts proved here.

## When is sigma known?

Rarely, but not never. Student (1908) described the situation in routine laboratory work. When the same kind of experiment is repeated many times, a long series of results can pin down the standard deviation "once and for all". That value can then be used for later short series.

A modern equivalent is a measuring instrument whose error has been characterized by its manufacturer or by a calibration study. In those cases the variability is a property of the measurement process, established independently of the current sample, and the $z$ interval is appropriate.

In most medical studies, though, the variability between patients is part of what is unknown. It has to be estimated from the same data as the mean.

## What goes wrong when s replaces sigma

The natural estimate of $\sigma$ is the **sample standard deviation**,

$$s = \sqrt{\frac{1}{n-1}\sum_{i=1}^{n}(x_i - \bar{x})^2},$$

where $x_1, \dots, x_n$ are the observations and $\bar{x}$ is their mean. (The divisor $n - 1$ has a reason, which a later section gives.) Then $s/\sqrt{n}$ is the **estimated standard error** of the mean.

Substituting $s$ for $\sigma$ gives $\bar{x} \pm 1.96\,s/\sqrt{n}$ at 95%. This was standard practice before 1908, and Student described it in the opening of his paper: assume the mean is normal with standard deviation $s/\sqrt{n}$, and use the normal tables. He also saw the weakness. As the number of experiments decreases, $s$ itself becomes subject to an increasing error. He complained that "no one has yet told us very clearly where the limit between 'large' and 'small' samples is to be drawn" (Student, 1908).

How large is the problem? Simulation can say. The script `confidence-intervals-for-a-mean.py` draws samples of size $n$ from a standard normal population, 10,000 samples for each of 30 seeds. It records how often $\bar{x} \pm 1.96\,s/\sqrt{n}$ contains the true mean of 0. The table gives the median over the 30 runs.

| $n$ | 3 | 5 | 10 | 20 | 30 | 50 | 100 |
|---|---|---|---|---|---|---|---|
| Coverage of $\bar{x} \pm 1.96\,s/\sqrt{n}$ | 0.810 | 0.879 | 0.920 | 0.935 | 0.941 | 0.945 | 0.948 |

The population is perfectly normal, and still the interval that claims 95% covers 81% of the time with 3 observations, 88% with 5 and 92% with 10. It approaches 95% only as $n$ grows into the dozens.

**Example (why the two errors do not cancel).** The errors of a too-small $s$ and a too-large $s$ do not cancel, because coverage does not respond symmetrically to width. The sample standard deviation is sometimes smaller than $\sigma$ and sometimes larger. When it is small the interval is too narrow; when it is large, too wide. An interval of $\pm c$ true standard errors covers with probability $2\Phi(c) - 1$, where $\Phi$ is the standard normal distribution function. This curve bends. Below $c = 1.96$ it falls away quickly; above it, it creeps toward 1, because there is little probability left to catch. So a too-narrow interval loses more coverage than an equally too-wide one gains. On top of that, $s$ is on average slightly smaller than $\sigma$. On balance coverage falls, and the smaller the sample, the more $s$ varies and the larger the loss.

**The formal version.** The interval $\bar{x} \pm 1.96\,s/\sqrt{n}$ contains $\mu$ exactly when $|Z| \le 1.96\,S/\sigma$, where $Z = (\bar{X} - \mu)/(\sigma/\sqrt{n})$ is standard normal. For a normal sample $Z$ and $S$ are independent (fact 3 below, proved in this article). So for a sample whose standard deviation is $c$ times $\sigma$ the interval covers with probability $g(c) = 2\Phi(1.96\,c) - 1$, and the coverage is the average $E[g(S/\sigma)]$. The slope of $g$ is $g'(c) = 2 \times 1.96\,\phi(1.96\,c)$, with $\phi$ the standard normal density. It is positive and falls as $c$ rises from 0, so $g$ is concave and lies below its tangent line at $c = 1$:

$$g(c) \le g(1) + g'(1)\,(c - 1), \qquad \text{with equality only at } c = 1.$$

Taking expectations with $c = S/\sigma$, and noting that $S$ differs from $\sigma$ with probability 1,

$$E\left[g(S/\sigma)\right] < g(1) + g'(1)\left(\frac{E(S)}{\sigma} - 1\right), \qquad g(1) = 2\Phi(1.96) - 1 = 0.950004.$$

The last term is negative as well, because $E(S) < \sigma$. The reason is that $S$ varies: $0 < \operatorname{Var}(S) = E(S^2) - E(S)^2 = \sigma^2 - E(S)^2$, using $E(S^2) = \sigma^2$, which the section on the divisor proves. So, for a normal population, the coverage is below $g(1)$ at every sample size, by both effects named above. Here $g(1)$ is the coverage the same interval would have with $\sigma$ known.

One detail of rounding is worth stating exactly. With the exact quantile $z_{0.975} = 1.959964$ in place of 1.96, $g(1)$ is exactly 0.95, and the same argument shows that the coverage is below 95% for every $n$. With 1.96 itself, $g(1)$ exceeds 0.95 by 0.000004. The coverage, which is exactly $P(|T_{n-1}| \le 1.96)$, stays below 0.95 for every sample size of practical interest, but the script finds that it passes 0.95 once $n$ reaches about 65,900, where the deficit from estimating $\sigma$ has become smaller than that 0.000004.

The repair, then, is a larger critical value that pays for the variability of $s$. Finding it means finding the distribution of the ratio

$$T = \frac{\bar{X} - \mu}{S/\sqrt{n}},$$

where capital letters again mark quantities that are random before the sample is drawn. That was Student's problem.

## The t distribution

Here is the plan of the derivation, before the details. The ratio $T$ is the familiar $z$ pivot with $\sigma$ replaced by $S$. We will write it as a standard normal variable divided by a random "correction factor" $S/\sigma$. If we know the distribution of that factor, and know it is independent of the numerator, the distribution of $T$ follows. Three facts about normal samples supply exactly that. The next subsection states them, and the one after it proves all three with a single rotation of coordinates.

### Three facts about normal samples

Suppose $X_1, \dots, X_n$ are independent draws from a normal population with mean $\mu$ and standard deviation $\sigma$, with $n \ge 2$. Let $\bar{X}$ be their mean and $S^2$ their sample variance (with divisor $n - 1$).

**1. The mean is normal.** $\bar{X}$ has a [[normal-distribution|normal distribution]] with mean $\mu$ and standard deviation $\sigma/\sqrt{n}$, so

$$Z = \frac{\bar{X} - \mu}{\sigma/\sqrt{n}}$$

is standard normal. This is the pivot of the known-$\sigma$ interval in [[confidence-intervals-and-coverage|Confidence Intervals and Coverage]].

**2. The scaled variance is chi-squared.** We need a name for the distribution of a sum of squared normals. A **chi-squared distribution with $\nu$ degrees of freedom**, written $\chi^2_\nu$, is the distribution of

$$Z_1^2 + Z_2^2 + \cdots + Z_\nu^2,$$

where $Z_1, \dots, Z_\nu$ are independent standard normal variables. Three properties follow at once from this definition, and later articles rely on them:

- *Its mean is $\nu$.* Each $Z_j^2$ has expectation $\operatorname{Var}(Z_j) = 1$, and there are $\nu$ of them.
- *Its variance is $2\nu$.* For a standard normal $Z$ with density $\phi$, integrate by parts with $u = z^3$ and $dv = z\phi(z)\,dz$, for which $v = -\phi(z)$ because $\phi'(z) = -z\phi(z)$. The boundary term $-z^3\phi(z)$ vanishes at $\pm\infty$, so $E(Z^4) = \int z^4\phi(z)\,dz = 3\int z^2\phi(z)\,dz = 3$. Hence $\operatorname{Var}(Z^2) = E(Z^4) - [E(Z^2)]^2 = 3 - 1 = 2$, and the variances of the $\nu$ independent terms add.
- *Independent chi-squared variables add.* If $U$ is $\chi^2_a$ and $V$ is an independent $\chi^2_b$, then $U + V$ is a sum of $a + b$ independent squared standard normals, so it is $\chi^2_{a+b}$. The degrees of freedom add.

For a normal sample, the scaled sample variance

$$V = \frac{(n-1)S^2}{\sigma^2} = \sum_{i=1}^{n}\left(\frac{X_i - \bar{X}}{\sigma}\right)^2$$

has a $\chi^2_{n-1}$ distribution. It looks like a sum of $n$ squared standardized deviations, but the deviations are not independent. Deviations from the sample mean always sum to zero, so once $n - 1$ of them are known, the last is determined. One degree of freedom is used up by estimating $\mu$ with $\bar{X}$, and $n - 1$ remain. As a check, the mean of $V$ is $n - 1$, which says $E(S^2) = \sigma^2$; the section on the divisor below proves the same thing another way.

**3. The mean and the variance are independent.** For a normal population, and only for a normal population, $\bar{X}$ and $S^2$ are statistically independent. Knowing how spread out a sample is tells nothing about where its mean fell. Student derived the distribution of the sample standard deviation of a normal sample in Section I of his paper, and showed in Section II that it is uncorrelated with the sample mean. The independence is proved below. The "only" is cited, not proved here. Geary (1936) and Lukacs (1942) showed that if $\bar{X}$ and $S^2$ of an independent sample of size $n \ge 2$ are independent, the population must be normal, under conditions on the population's moments that the two papers state. (A population concentrated at one value is the trivial exception, or the normal with $\sigma = 0$: its $S^2$ is always 0.)

### Proof of the three facts: a rotation

Here is the idea. Standardize the observations, so that the sample becomes a point $Z = (Z_1, \dots, Z_n)$ in $n$-dimensional space whose coordinates are independent standard normal variables. The density of such a point depends only on its distance from the origin, so it is the same after any rotation of the axes. Choose a rotation whose first axis points along $(1, 1, \dots, 1)$. The first new coordinate then carries the sample mean, the other $n - 1$ carry the deviations from it, and the new coordinates are again independent standard normal variables. The three facts can be read off.

Three properties of joint densities and independence are used and cited, not proved here (Casella and Berger, 2002, the chapter "Multiple Random Variables"):

- *The product rule.* Random variables $Z_1, \dots, Z_n$ with densities are independent exactly when their joint density is the product of their individual densities.
- *The linear change of variables.* If the random vector $Z$ has joint density $f$ and $Q$ is an invertible $n \times n$ matrix, then $W = QZ$ has joint density $f(Q^{-1}w)/\lvert\det Q\rvert$.
- *Functions of independent variables.* If $(Y_1, \dots, Y_k)$ and $(Y_{k+1}, \dots, Y_n)$ are independent random vectors, then any function of the first is independent of any function of the second. In particular, functions $g_i(Y_i)$ of mutually independent variables $Y_i$ are mutually independent.

Everything else in the proof is written out.

**Step 1: rotating independent standard normal variables gives independent standard normal variables.** Let $Z_1, \dots, Z_n$ be independent standard normal variables and let $Q$ be an **orthogonal** matrix, one with $QQ^{\mathsf{T}} = I$. Then the components of $W = QZ$ are independent standard normal variables.

*Proof.* By the product rule, the joint density of $Z$ is

$$f(z) = \prod_{i=1}^{n}\frac{1}{\sqrt{2\pi}}\,e^{-z_i^2/2} = (2\pi)^{-n/2}\,e^{-\lVert z\rVert^2/2}, \qquad \lVert z\rVert^2 = z_1^2 + \cdots + z_n^2.$$

It depends on $z$ only through the squared length $\lVert z\rVert^2$. For an orthogonal matrix, $Q^{-1} = Q^{\mathsf{T}}$, so $Q^{\mathsf{T}}Q = I$ as well. Its determinant is $\pm 1$, because $(\det Q)^2 = \det(QQ^{\mathsf{T}}) = 1$. And it preserves length: $\lVert Q^{\mathsf{T}}w\rVert^2 = w^{\mathsf{T}}QQ^{\mathsf{T}}w = \lVert w\rVert^2$. By the linear change of variables, the joint density of $W$ is

$$f(Q^{\mathsf{T}}w) = (2\pi)^{-n/2}\,e^{-\lVert w\rVert^2/2} = \prod_{i=1}^{n}\frac{1}{\sqrt{2\pi}}\,e^{-w_i^2/2}.$$

This is a product of $n$ standard normal densities. Integrating out all coordinates but one shows that each $W_i$ has the standard normal density, since each factor integrates to 1. The joint density is therefore the product of the individual densities, and by the product rule the $W_i$ are independent. $\blacksquare$

This step is where normality is used: the joint density of independent standard normal coordinates depends on the point only through its distance from the origin.

**Step 2: an orthogonal matrix whose first row carries the mean.** Let $Q$ be the $n \times n$ matrix with rows

$$q_1 = \frac{1}{\sqrt{n}}\,(1, 1, \dots, 1), \qquad q_k = \frac{1}{\sqrt{k(k-1)}}\,(\underbrace{1, \dots, 1}_{k-1},\ -(k-1),\ 0, \dots, 0), \quad k = 2, \dots, n.$$

Row $k$ has $k - 1$ ones, then the entry $-(k-1)$ in position $k$, then zeros. For $n = 3$ the rows are $(1, 1, 1)/\sqrt{3}$, $(1, -1, 0)/\sqrt{2}$ and $(1, 1, -2)/\sqrt{6}$. This is Helmert's matrix. Its rows are orthonormal, by three checks:

- *Each row has length 1.* For $q_1$, $n \cdot \tfrac{1}{n} = 1$. For $q_k$, the squares sum to $\dfrac{(k-1) + (k-1)^2}{k(k-1)} = \dfrac{(k-1)\,k}{k(k-1)} = 1$.
- *Each $q_k$ with $k \ge 2$ is perpendicular to $q_1$.* The entries of $q_k$ sum to $\dfrac{(k-1) - (k-1)}{\sqrt{k(k-1)}} = 0$.
- *Two rows $q_j$ and $q_k$ with $2 \le j < k$ are perpendicular.* The nonzero entries of $q_j$ lie in positions 1 to $j$, where $q_k$ is constant, equal to $1/\sqrt{k(k-1)}$. So $q_j \cdot q_k$ is that constant times the sum of the entries of $q_j$, which is 0.

Orthonormal rows mean $QQ^{\mathsf{T}} = I$, so $Q$ is orthogonal.

**Step 3: reading off the three facts.** Let $Z_i = (X_i - \mu)/\sigma$. The $Z_i$ are independent, because the $X_i$ are and each $Z_i$ is a function of its own $X_i$ (the third cited property), and each is standard normal ([[normal-distribution|standardization]]). Set $W = QZ$ with the matrix of step 2. By step 1, $W_1, \dots, W_n$ are independent standard normal variables. Write $\bar{Z}$ for the mean of the $Z_i$, so that $\bar{Z} = (\bar{X} - \mu)/\sigma$ and $Z_i - \bar{Z} = (X_i - \bar{X})/\sigma$.

The first coordinate is

$$W_1 = q_1 \cdot Z = \frac{1}{\sqrt{n}}\sum_{i=1}^{n} Z_i = \sqrt{n}\,\bar{Z} = \frac{\bar{X} - \mu}{\sigma/\sqrt{n}}.$$

The rotation preserves length, $\lVert W\rVert^2 = Z^{\mathsf{T}}Q^{\mathsf{T}}QZ = \lVert Z\rVert^2$. Expanding the square, $\sum_i (Z_i - \bar{Z})^2 = \sum_i Z_i^2 - 2\bar{Z}\sum_i Z_i + n\bar{Z}^2 = \sum_i Z_i^2 - n\bar{Z}^2$. So

$$\frac{(n-1)S^2}{\sigma^2} = \sum_{i=1}^{n}(Z_i - \bar{Z})^2 = \lVert Z\rVert^2 - n\bar{Z}^2 = \lVert W\rVert^2 - W_1^2 = W_2^2 + W_3^2 + \cdots + W_n^2.$$

Now the three facts follow.

- *Fact 1.* $W_1$ is standard normal, and $W_1$ is exactly the $Z$ of fact 1. So $\bar{X} = \mu + (\sigma/\sqrt{n})\,W_1$ is normal with mean $\mu$ and standard deviation $\sigma/\sqrt{n}$.
- *Fact 2.* $(n-1)S^2/\sigma^2$ is a sum of the squares of $n - 1$ independent standard normal variables, $W_2, \dots, W_n$. By definition that is $\chi^2_{n-1}$.
- *Fact 3.* $\bar{X}$ is a function of $W_1$ alone, and $S^2 = \sigma^2(W_2^2 + \cdots + W_n^2)/(n-1)$ is a function of $W_2, \dots, W_n$ alone. The variable $W_1$ is independent of the vector $(W_2, \dots, W_n)$: their joint density $\phi(w_1)\prod_{i \ge 2}\phi(w_i)$ factors into a function of $w_1$ times a function of the rest. By the third cited property, $\bar{X}$ and $S^2$ are therefore independent. $\blacksquare$

The count of degrees of freedom is now literal. The sample has $n$ independent coordinates. After the rotation one of them, $W_1$, holds the mean, and the remaining $n - 1$ hold the variance.

The identity behind fact 2 holds for any numbers, not only for random ones: if $w = Qx$, then $w_1 = \sqrt{n}\,\bar{x}$ and $w_2^2 + \cdots + w_n^2 = \sum_i (x_i - \bar{x})^2$. The script checks it on the ten sleep differences worked below. Their first rotated coordinate is $\sqrt{10} \times 1.58 = 4.996$, and the squares of the other nine sum to 13.616, the sum of squared deviations found there. [[one-way-anova|One-Way Analysis of Variance]] uses the same argument, with a rotation whose first axis is weighted by the group sizes, for its between-groups sum of squares.

### The chi-squared density

The definition of $\chi^2_\nu$ as a sum of squares is enough for the three facts. Computing probabilities, and deriving the density of $t$ below, needs its density as well. A chi-squared variable with $\nu$ degrees of freedom has density

$$f_\nu(x) = \frac{x^{\nu/2 - 1}\,e^{-x/2}}{2^{\nu/2}\,\Gamma(\nu/2)}, \qquad x > 0,$$

and 0 for $x \le 0$. Here $\Gamma$ is the **gamma function**, $\Gamma(a) = \int_0^\infty u^{a-1}e^{-u}\,du$ for $a > 0$. Integration by parts gives $\Gamma(a + 1) = a\,\Gamma(a)$, and $\Gamma(1) = 1$, so $\Gamma(k) = (k-1)!$ for whole numbers $k$: the gamma function extends the factorial. The substitution $u = x/2$ turns its definition into the form used below,

$$\int_0^\infty x^{a-1}e^{-x/2}\,dx = 2^a\,\Gamma(a). \qquad (1)$$

The idea of the proof is induction on $\nu$: find the density of one squared normal directly, then add one squared normal at a time. One more property of densities is cited, not proved here, the **convolution formula** (Casella and Berger, 2002, the chapter "Properties of a Random Sample"): if $U$ and $Y$ are independent and positive with densities $f_U$ and $f_Y$, then $U + Y$ has density $\int_0^x f_U(u)\,f_Y(x - u)\,du$ at $x > 0$.

*Proof.* *One degree of freedom.* For $x > 0$, $P(Z^2 \le x) = P(-\sqrt{x} \le Z \le \sqrt{x}) = 2\Phi(\sqrt{x}) - 1$. Differentiating, the density of $Z^2$ is

$$2\phi(\sqrt{x}) \cdot \frac{1}{2\sqrt{x}} = \frac{x^{-1/2}\,e^{-x/2}}{\sqrt{2\pi}}.$$

A density integrates to 1, so $\int_0^\infty x^{-1/2}e^{-x/2}\,dx = \sqrt{2\pi}$. By (1) with $a = \tfrac12$ the same integral is $2^{1/2}\,\Gamma(\tfrac12)$. Hence $\Gamma(\tfrac12) = \sqrt{\pi}$, and the density of $Z^2$ is $f_1$.

*From $\nu$ to $\nu + 1$.* Suppose the formula holds for $\nu$. A $\chi^2_{\nu+1}$ variable is $U + Y$ with $U$ distributed as $\chi^2_\nu$ and $Y = Z_{\nu+1}^2$ an independent $\chi^2_1$. By the convolution formula its density at $x > 0$ is

$$\int_0^x \frac{u^{\nu/2-1}e^{-u/2}}{2^{\nu/2}\Gamma(\nu/2)} \cdot \frac{(x-u)^{-1/2}e^{-(x-u)/2}}{\sqrt{2\pi}}\,du = \frac{e^{-x/2}}{2^{\nu/2}\Gamma(\nu/2)\sqrt{2\pi}}\int_0^x u^{\nu/2-1}(x-u)^{-1/2}\,du.$$

Substituting $u = xs$ in the last integral gives $x^{\nu/2 - 1} \cdot x^{-1/2} \cdot x\int_0^1 s^{\nu/2-1}(1-s)^{-1/2}\,ds = B\,x^{(\nu+1)/2 - 1}$, where $B$ is a positive constant that does not depend on $x$. It is finite because both exponents exceed $-1$. So the density of $U + Y$ is $C\,x^{(\nu+1)/2-1}e^{-x/2}$ for some constant $C$. The constant is fixed by the requirement that a density integrate to 1: by (1) with $a = (\nu+1)/2$, $C = 1/\left[2^{(\nu+1)/2}\,\Gamma\!\left(\tfrac{\nu+1}{2}\right)\right]$. That is $f_{\nu+1}$. $\blacksquare$

Two consequences are used later. Let $V$ be $\chi^2_\nu$. By (1) and $\Gamma(a + 1) = a\,\Gamma(a)$,

$$E\!\left(\frac{1}{V}\right) = \frac{\int_0^\infty x^{\nu/2-2}e^{-x/2}\,dx}{2^{\nu/2}\Gamma(\nu/2)} = \frac{2^{\nu/2-1}\,\Gamma(\nu/2 - 1)}{2^{\nu/2}\,\Gamma(\nu/2)} = \frac{1}{2(\nu/2 - 1)} = \frac{1}{\nu - 2} \quad (\nu > 2),$$

$$E\!\left(\sqrt{V}\right) = \frac{\int_0^\infty x^{(\nu+1)/2-1}e^{-x/2}\,dx}{2^{\nu/2}\Gamma(\nu/2)} = \frac{\sqrt{2}\;\Gamma\!\left(\frac{\nu+1}{2}\right)}{\Gamma\!\left(\frac{\nu}{2}\right)}.$$

For $\nu \le 2$ the first integral diverges at 0. The second gives the average of the sample standard deviation of a normal sample. Since $S = \sigma\sqrt{V/(n-1)}$ with $V$ distributed as $\chi^2_{n-1}$, $E(S) = \sigma\sqrt{2/(n-1)}\;\Gamma(n/2)/\Gamma((n-1)/2)$. That is $0.886\,\sigma$ for $n = 3$ and $0.973\,\sigma$ for $n = 10$: slightly below $\sigma$, as the example above required.

### Dividing out sigma

The **$t$ distribution with $\nu$ degrees of freedom** is defined as the distribution of

$$T = \frac{Z}{\sqrt{V/\nu}},$$

where $Z$ is standard normal, $V$ is $\chi^2_\nu$, and the two are independent. In words: a standard normal divided by the square root of an independent chi-squared over its degrees of freedom.

Facts 1 to 3 supply exactly these ingredients, with $\nu = n - 1$: the $Z$ of fact 1 is standard normal, the $V$ of fact 2 is $\chi^2_{n-1}$, and by fact 3 they are independent, since $Z$ is a function of $\bar{X}$ and $V$ of $S^2$. Substituting them,

$$\frac{Z}{\sqrt{V/(n-1)}} = \frac{(\bar{X} - \mu)\big/(\sigma/\sqrt{n})}{\sqrt{S^2/\sigma^2}} = \frac{\bar{X} - \mu}{\sigma/\sqrt{n}} \cdot \frac{\sigma}{S} = \frac{\bar{X} - \mu}{S/\sqrt{n}}.$$

The unknown $\sigma$ cancels. That is the whole point, and it gives the result this section set out to reach.

**Theorem (Student's ratio).** If $X_1, \dots, X_n$ are independent draws from a normal population with mean $\mu$ and standard deviation $\sigma$, and $n \ge 2$, then

$$T = \frac{\bar{X} - \mu}{S/\sqrt{n}}$$

has the $t$ distribution with $n - 1$ degrees of freedom, whatever the values of $\mu$ and $\sigma$.

It is therefore a pivot: a quantity involving the unknown $\mu$ whose distribution is completely known. What has been proved and what has been cited can now be stated exactly. The three facts and the theorem are proved in full above, given the three cited properties of joint densities and independence. Casella and Berger (2002), in the chapter "Properties of a Random Sample", prove the three facts by a different route.

### The density of t

The $t$ distribution with $\nu$ degrees of freedom has density

$$f(t) = \frac{\Gamma\!\left(\frac{\nu+1}{2}\right)}{\sqrt{\nu\pi}\;\Gamma\!\left(\frac{\nu}{2}\right)}\left(1 + \frac{t^2}{\nu}\right)^{-(\nu+1)/2}.$$

This is the density given in the NIST handbook (§1.3.6.6.4), written there with the beta function, which is equivalent. It follows from the chi-squared density of the previous subsection, and so it rests on the cited convolution formula as well as the product rule. The idea: fix the value of $V$, where $T \le t$ is an event about $Z$ alone, then average over $V$.

*Derivation.* Let $T = Z/\sqrt{V/\nu}$ with $Z$ standard normal and $V$ an independent $\chi^2_\nu$. By the product rule the joint density of $(Z, V)$ is $\phi(z)\,f_\nu(v)$. The event $T \le t$ is the event $Z \le t\sqrt{V/\nu}$, so integrating the joint density over it, first in $z$,

$$P(T \le t) = \int_0^\infty \Phi\!\left(t\sqrt{v/\nu}\right) f_\nu(v)\,dv.$$

Differentiate with respect to $t$ under the integral sign. (That is allowed here because the derivative of the integrand, $\phi(t\sqrt{v/\nu})\sqrt{v/\nu}\,f_\nu(v)$, is at most $\sqrt{v/\nu}\,f_\nu(v)/\sqrt{2\pi}$ for every $t$, and that bound has a finite integral.) With $\phi(z) = e^{-z^2/2}/\sqrt{2\pi}$ and the formula for $f_\nu$,

$$f(t) = \int_0^\infty \frac{e^{-t^2 v/(2\nu)}}{\sqrt{2\pi}}\sqrt{\frac{v}{\nu}}\cdot\frac{v^{\nu/2-1}e^{-v/2}}{2^{\nu/2}\Gamma(\nu/2)}\,dv = \frac{1}{\sqrt{2\pi\nu}\;2^{\nu/2}\,\Gamma(\nu/2)}\int_0^\infty v^{(\nu+1)/2 - 1}\,e^{-\frac{v}{2}\left(1 + t^2/\nu\right)}\,dv.$$

Substitute $x = v\,(1 + t^2/\nu)$. The integral becomes $(1 + t^2/\nu)^{-(\nu+1)/2}\int_0^\infty x^{(\nu+1)/2-1}e^{-x/2}\,dx$, which by (1) equals $(1 + t^2/\nu)^{-(\nu+1)/2}\,2^{(\nu+1)/2}\,\Gamma\!\left(\tfrac{\nu+1}{2}\right)$. The powers of 2 combine to $2^{(\nu+1)/2}/(\sqrt{2}\cdot 2^{\nu/2}) = 1$, which leaves the stated density. $\blacksquare$

Two special cases can be read from the formula. With $\nu = 1$, $\Gamma(1) = 1$ and $\Gamma(\tfrac12) = \sqrt{\pi}$ give $f(t) = 1/[\pi(1 + t^2)]$, the Cauchy density, whose tails are so heavy that it has no mean: $\int_0^\infty t/(1 + t^2)\,dt$ diverges. As $\nu$ grows, the factor $(1 + t^2/\nu)^{-(\nu+1)/2}$ tends to $e^{-t^2/2}$, the shape of the normal density, by the limit $(1 + a/m)^m \to e^a$. The table of critical values below shows the approach to the normal numerically.

The density is symmetric and bell-shaped like the normal, but with heavier tails, and closer to the normal as the degrees of freedom grow. The heavier tails are the variability of $S$ made visible: a sample whose $S$ happens to be small produces a large ratio.

{{figure: t-densities.svg | Left: the t densities with 1, 4 and 9 degrees of freedom against the standard normal. They look alike in the middle. Right: the upper tail magnified, which is where they differ and where a 95% interval's critical value lives. The labels give the probability of falling beyond 1.96 in either direction: 0.050 for the normal, 0.082 with 9 degrees of freedom, 0.122 with 4 and 0.300 with 1. That extra tail probability is exactly the coverage the plain substitution loses.}}

The tail numbers in the figure explain the coverage table above. With 9 degrees of freedom, the probability of a value beyond $\pm 1.96$ is 0.082 rather than 0.05, so $\bar{x} \pm 1.96\,s/\sqrt{n}$ covers about 92% of the time for samples of 10, as the simulation found. For $\nu > 2$ the variance of $T$ is $\nu/(\nu - 2)$, for example $9/7 = 1.29$ with 9 degrees of freedom, against 1 for the standard normal. The proof is short. $T$ has mean 0 by symmetry, so its variance is $E(T^2) = E(Z^2 \cdot \nu/V)$. Since $Z$ and $V$ are independent, the expectation of the product is the product of the expectations, $E(Z^2) \cdot \nu \cdot E(1/V) = 1 \cdot \nu \cdot \tfrac{1}{\nu - 2}$, by the value of $E(1/V)$ found with the chi-squared density. For $\nu \le 2$ that expectation is infinite, and so is the variance of $T$.

### Inverting the pivot

The interval now follows by the steps used for $z$. Let $t_{n-1,\,1-\alpha/2}$ be the point with probability $1 - \alpha/2$ below it under the $t$ curve with $n - 1$ degrees of freedom. The density is symmetric about 0, so the probability below $-t_{n-1,\,1-\alpha/2}$ is $\alpha/2$ as well, and

$$P\left(-t_{n-1,\,1-\alpha/2} \le \frac{\bar{X} - \mu}{S/\sqrt{n}} \le t_{n-1,\,1-\alpha/2}\right) = 1 - \alpha.$$

Multiply the inequalities by $S/\sqrt{n}$, which is positive, subtract $\bar{X}$, and multiply by $-1$, which reverses both. The event is unchanged, so

$$P\left(\bar{X} - t_{n-1,\,1-\alpha/2}\frac{S}{\sqrt{n}} \le \mu \le \bar{X} + t_{n-1,\,1-\alpha/2}\frac{S}{\sqrt{n}}\right) = 1 - \alpha.$$

For a normal population this holds exactly, for every sample size $n \ge 2$. The resulting **$t$ interval** is

$$\bar{x} \pm t_{n-1,\,1-\alpha/2}\frac{s}{\sqrt{n}}.$$

It has the same shape as the $z$ interval. Only the critical value has changed, and it now depends on $n$.

### Critical values

How much larger is the new critical value? A lot for small samples, and very little for large ones. The values below are computed by the article's script. They agree with scipy to within $2 \times 10^{-11}$, and with the NIST handbook's printed table (§1.3.6.7.2) to its three decimals.

| $n$ | Degrees of freedom | $t_{n-1,\,0.95}$ | $t_{n-1,\,0.975}$ | $t_{n-1,\,0.995}$ |
|---|---|---|---|---|
| 2 | 1 | 6.314 | 12.706 | 63.657 |
| 3 | 2 | 2.920 | 4.303 | 9.925 |
| 5 | 4 | 2.132 | 2.776 | 4.604 |
| 10 | 9 | 1.833 | 2.262 | 3.250 |
| 20 | 19 | 1.729 | 2.093 | 2.861 |
| 30 | 29 | 1.699 | 2.045 | 2.756 |
| 100 | 99 | 1.660 | 1.984 | 2.626 |
| normal | $\infty$ | 1.645 | 1.960 | 2.576 |

The middle column gives the multiplier for a two-sided 95% interval. With two observations it is 12.7, an honest admission of how little two numbers say about spread. By $n = 30$ it is 2.045, about 4% above 1.96, and by $n = 100$ the difference is 1%.

The often-quoted rule that the normal can replace $t$ "above 30" is, in the light of this table, a statement about gradual convergence, not a threshold where anything changes.

## Why the divisor is n - 1

The sample variance divides by $n - 1$ rather than $n$. Why? Because squared deviations from the sample mean run systematically small. The sample mean is, by construction, the value closest to the data, closer than the true mean $\mu$. So the sum of squared deviations from $\bar{X}$ is smaller than the sum from $\mu$, and the derivation below shows by exactly how much.

Add and subtract $\mu$ inside each deviation and expand:

$$\sum_{i=1}^{n}(X_i - \bar{X})^2 = \sum_{i=1}^{n}(X_i - \mu)^2 - n(\bar{X} - \mu)^2.$$

(The cross term is $-2(\bar{X} - \mu)\sum_i (X_i - \mu) = -2n(\bar{X} - \mu)^2$, which combines with the $+n(\bar{X} - \mu)^2$ from the squares.) Now take expectations. Each $(X_i - \mu)^2$ has expectation $\sigma^2$, and $(\bar{X} - \mu)^2$ has expectation $\sigma^2/n$, the squared standard error. So

$$E\left[\sum_{i=1}^{n}(X_i - \bar{X})^2\right] = n\sigma^2 - n\cdot\frac{\sigma^2}{n} = (n-1)\sigma^2.$$

Dividing by $n - 1$ therefore gives an estimate of $\sigma^2$ that is right on average, an **unbiased** estimate. Dividing by $n$ gives one that is too small on average by the factor $(n-1)/n$. This holds for any population with a finite variance, not only normal ones.

The script checks it with samples of 5 from a normal population with $\sigma^2 = 1$. Over 30 runs of 10,000 samples, the average of $s^2$ was 0.998 with the divisor $n - 1$ and 0.798 with the divisor $n$, against the theoretical 1 and 0.8.

Student himself used the divisor $n$, which was the custom at the time, and tabulated the distribution of $z = (\bar{x} - \mu)/s$ with that $s$. The modern statistic is a rescaling of his. Since $s_{n-1} = s_n\sqrt{n/(n-1)}$,

$$t = \frac{\bar{x} - \mu}{s_{n-1}/\sqrt{n}} = \frac{\bar{x} - \mu}{s_n}\sqrt{n-1} = z\sqrt{n-1}.$$

The two carry the same information, and give the same intervals once the matching table is used.

## Student's sleep data

Now the method can meet real data, and the data have a story of their own.

"Student" was the pen name of William Sealy Gosset, an Oxford chemistry graduate employed by Guinness. The brewery allowed its staff to publish only under pseudonyms (Trkulja and Hrabač, 2020). His paper's first illustration took data from a table published by Cushny and Peebles, from a within-patient trial of sleeping drugs at Kalamazoo (Senn and Richardson, 1994). Student's table gives, for each of ten patients, the average hours of sleep gained with each of two drugs, and the difference between them.

His citation does not quite match the original. He dated the paper 1904 and named the drugs as the two optical isomers of hyoscyamine hydrobromide. The paper in fact appeared in 1905, titled "The action of optical isomers. II. Hyoscines". Senn and Richardson (1994) trace how the data were misquoted by Student and later by Fisher, and discuss the trial itself. This article uses Student's numbers as printed and calls the drugs simply drug 1 and drug 2.

Because the same patients took both drugs, the comparison reduces to one sample: the ten differences, drug 2 minus drug 1. The question is the mean difference $\mu$ in a population of such patients. (Treating paired data this way is the subject of [[paired-samples-t-test|The Paired Samples t-Test]]. The mean and standard deviation of the differences are written $\bar{d}$ and $s_d$.)

| Patient | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Drug 1 | 0.7 | −1.6 | −0.2 | −1.2 | −0.1 | 3.4 | 3.7 | 0.8 | 0.0 | 2.0 |
| Drug 2 | 1.9 | 0.8 | 1.1 | 0.1 | −0.1 | 4.4 | 5.5 | 1.6 | 4.6 | 3.4 |
| Difference $d_i$ | 1.2 | 2.4 | 1.3 | 1.3 | 0.0 | 1.0 | 1.8 | 0.8 | 4.6 | 1.4 |
| $d_i - \bar{d}$ | −0.38 | 0.82 | −0.28 | −0.28 | −1.58 | −0.58 | 0.22 | −0.78 | 3.02 | −0.18 |

**Step 1, the mean.** The differences sum to 15.8, so $\bar{d} = 15.8/10 = 1.580$ hours.

**Step 2, the standard deviation.** The squared deviations in the last row sum to 13.616, so

$$s_d = \sqrt{\frac{13.616}{9}} = 1.2300 \text{ hours}.$$

**Step 3, the standard error.** $s_d/\sqrt{n} = 1.2300/\sqrt{10} = 0.3890$ hours.

**Step 4, the critical value.** With $n - 1 = 9$ degrees of freedom, $t_{9,\,0.975} = 2.2622$.

**Step 5, the interval.** The margin of error is $2.2622 \times 0.3890 = 0.8799$. The 95% confidence interval for the mean extra sleep from drug 2 over drug 1 is

$$1.580 \pm 0.880 = [0.700,\ 2.460] \text{ hours}.$$

{{figure: sleep-interval.svg | The ten differences in Student's sleep data (dots; two patients share the value 1.3) and the 95% t interval for their mean, 0.70 to 2.46 hours. Notice that the whole interval sits well clear of zero: nine patients slept longer on drug 2 and the tenth slept the same. Patient 9, at 4.6 hours, is the one large difference.}}

What does the interval say? The data are consistent with drug 2 adding anything from about 0.7 to about 2.5 hours of sleep over drug 1. They are not consistent with the drugs being equally effective, since zero lies outside. At other levels, $t_{9,\,0.95} = 1.8331$ gives the 90% interval $[0.867, 2.293]$, and $t_{9,\,0.995} = 3.2498$ gives the 99% interval $[0.316, 2.844]$, which still excludes zero.

What would the plain substitution have reported? With 1.96 in place of 2.2622, the 95% interval would have been $1.580 \pm 1.96 \times 0.3890 = [0.818, 2.342]$. Its margin is 13% narrower ($2.2622/1.96 = 1.154$), and with ten observations the simulation above says such an interval covers about 92% of the time, not 95%.

Student posed his own calculation differently, as the probability that drug 2 is the better soporific. In his notation $z = 1.580/1.1669 = 1.354$, using the standard deviation with divisor $n$. His table for ten experiments gave a probability of 0.9985, "or the odds are about 666 to one that 2 is the better soporific" (Student, 1908). The modern version of the same number is $t = 1.354 \times \sqrt{9} = 4.062$, and $P(T_9 \le 4.062) = 0.99858$. Today we would not read that number as the probability that the drug is better. It reappears as a one-sided $p$-value in [[one-sided-confidence-bounds-and-sample-size|One-Sided Confidence Bounds and Sample Size]] and [[hypothesis-tests-for-a-mean|Hypothesis Tests for a Mean]].

## When the population is not normal

The $t$ interval's exact 95% rests on all three facts about normal samples. Real data are rarely normal, and this section measures how much that matters.

Student (1908) assumed normality, noting that a small sample gives little information about the shape of the population anyway. He concluded that his curve represented the facts fairly well even when the population was not strictly normal. The simulation can test how fairly. The script repeated the coverage experiment for three populations:

- the normal population used above;
- the NHANES blood pressure population of [[confidence-intervals-and-coverage|Confidence Intervals and Coverage]], moderately skewed (skewness 1.04);
- a strongly skewed lognormal population, the exponential of a standard normal variable (skewness 6.18).

| $n$ | Normal, $t$ | Normal, 1.96 with $s$ | Blood pressure, $t$ | Blood pressure, 1.96 with $s$ | Lognormal, $t$ | Lognormal, 1.96 with $s$ |
|---|---|---|---|---|---|---|
| 3 | 0.949 | 0.810 | 0.939 | 0.795 | 0.837 | 0.675 |
| 5 | 0.951 | 0.879 | 0.934 | 0.859 | 0.821 | 0.741 |
| 10 | 0.950 | 0.920 | 0.936 | 0.904 | 0.841 | 0.808 |
| 30 | 0.950 | 0.941 | 0.943 | 0.933 | 0.883 | 0.873 |
| 100 | 0.951 | 0.948 | 0.948 | 0.945 | 0.917 | 0.915 |

{{figure: coverage-by-sample-size.svg | Coverage of the nominal 95% interval as the sample size grows, median of 30 runs of 10,000 samples. Solid: the t interval. Dashed: 1.96 times the estimated standard error. Read across the three panels: the t interval is exact for a normal population at every n, within two points of 95% for blood pressure, and well short for the strongly skewed lognormal population, where even 100 observations do not bring coverage back to 95%.}}

The three populations tell three different stories.

- **Normal.** The $t$ interval is exact, as the theory says, from $n = 3$ upward.
- **Blood pressure.** The $t$ interval loses one to two points of coverage at small $n$. That is roughly what Student's "fairly well" suggests, and far less than the plain substitution loses.
- **Lognormal.** Both intervals fail: 84% coverage at $n = 10$, and still 92% at $n = 100$.

Why does strong skewness hurt so much? The script's samples point to the third fact. For a skewed population, the sample mean and standard deviation are no longer independent. In the script's samples of 10, their correlation was −0.02 for the normal population, 0.55 for blood pressure and 0.88 for the lognormal.

The mechanism is easy to picture. With a long right tail, a sample that happens to miss the tail has both a low mean and a small standard deviation. Its interval is then too low and too narrow at once. So almost all the misses fall on one side: for the lognormal population at $n = 10$, 16.3% of intervals fell entirely below the true mean and 0.1% entirely above.

For strongly skewed data, a transformation (often the logarithm, with the interval then describing the geometric mean) or a resampling method such as the [[bootstrap-method|bootstrap]] is usually a better choice. With very small samples, though, no method can make up for the missing information about the tail. [[significance-testing|Significance Testing]] works a bootstrap interval for a mean difference.

## Choosing between z and t

The two intervals have the same form, point estimate plus or minus critical value times standard error:

| Case | Interval for $\mu$ | Critical value from |
|---|---|---|
| $\sigma$ known | $\bar{x} \pm z_{1-\alpha/2}\,\dfrac{\sigma}{\sqrt{n}}$ | standard normal |
| $\sigma$ unknown | $\bar{x} \pm t_{n-1,\,1-\alpha/2}\,\dfrac{s}{\sqrt{n}}$ | $t$ distribution, $n - 1$ degrees of freedom |

Both appear in this form, with $\bar{Y}$ and $N$ for $\bar{x}$ and $n$, in the NIST/SEMATECH *e-Handbook of Statistical Methods* (§7.1.4 for the first, §1.3.5.2 for the second). Choosing between them is straightforward.

- **Use $z$** when $\sigma$ comes from outside the sample: a known measurement process, or a value established by long experience. This is rare in medical research.
- **Use $t$** whenever $\sigma$ is estimated from the same sample. It is exact for a normal population at every sample size. For large samples it differs negligibly from $z$, so there is no sample size at which switching to $z$ is needed.
- **Check the shape of the data** before trusting either for a small sample. The $t$ interval tolerates moderate skewness. It does not tolerate strong skewness or outliers, which the nonparametric methods of a later topic, such as [[sign-and-signed-rank-tests|the sign and signed-rank tests]], are designed for.

## Worked problems

The first problem is an exercise from the course text's chapter on confidence intervals (Pagano, Gauvreau and Mattie, 2022), restated in our words and solved here; its last two parts, on sample size, are solved in [[one-sided-confidence-bounds-and-sample-size|One-Sided Confidence Bounds and Sample Size]]. The other three are posed on Student's sleep data to exercise the rotation, the $t$ distribution and the chi-squared distribution once each. Every number is recomputed by the article's script.

**Problem 1 (gestational ages).** *Among infants who undergo fetal surgery for congenital anomalies, gestational age at birth is approximately normal with unknown mean $\mu$ and unknown standard deviation. A random sample of 14 such infants has mean gestational age 29.6 weeks and standard deviation 3.6 weeks. (a) Construct a 95% confidence interval for $\mu$. (b) Find the length of the interval.*

*Solution.* (a) The interval is $[27.52, 31.68]$ weeks. The standard deviation is estimated from the sample, so the interval is $\bar{x} \pm t_{n-1,\,1-\alpha/2}\,s/\sqrt{n}$, exact if gestational age is normal, and close to exact since it is approximately normal. The estimated standard error is $3.6/\sqrt{14} = 0.9621$ weeks. With $14 - 1 = 13$ degrees of freedom, $t_{13,\,0.975} = 2.1604$, so the margin of error is $2.1604 \times 0.9621 = 2.079$ and the interval is $29.6 \pm 2.079$.

(b) The length is twice the margin, $2 \times 2.079 = 4.16$ weeks. Using 1.96 in place of 2.1604 would have given $[27.71, 31.49]$, about 9% shorter, and for 14 observations the coverage of that interval is $P(|T_{13}| \le 1.96) = 0.928$, not 0.95.

**Problem 2 (the smallest sample).** *For $n = 2$, express Student's ratio through the two observations, find the distribution function of $t$ with 1 degree of freedom, and derive the critical values 6.314, 12.706 and 63.657 in the first row of the table. Then find the 95% interval from the first two sleep patients alone, whose differences are 1.2 and 2.4 hours.*

*Solution.* The interval is $1.8 \pm 7.62 = [-5.82, 9.42]$ hours. For $n = 2$, Helmert's matrix has rows $(1, 1)/\sqrt{2}$ and $(1, -1)/\sqrt{2}$. So $\bar{X} = (X_1 + X_2)/2$, and the sum of squared deviations is the square of the second coordinate, $S^2 = (X_1 - X_2)^2/2$. The estimated standard error is $S/\sqrt{2} = |X_1 - X_2|/2$, half the distance between the two observations, and

$$T = \frac{\bar{X} - \mu}{|X_1 - X_2|/2}.$$

By the theorem, $T$ has the $t$ distribution with 1 degree of freedom, whose density is $1/[\pi(1 + t^2)]$. An antiderivative is $\arctan(t)/\pi$, which tends to $-\tfrac12$ as $t \to -\infty$, so the distribution function is

$$P(T \le t) = \frac12 + \frac{\arctan t}{\pi}, \qquad\text{and}\qquad t_{1,\,p} = \tan\!\left[\pi\left(p - \tfrac12\right)\right].$$

That gives $t_{1,\,0.95} = \tan(0.45\pi) = 6.314$, $t_{1,\,0.975} = \tan(0.475\pi) = 12.706$ and $t_{1,\,0.995} = \tan(0.495\pi) = 63.657$, the first row of the table. For the two patients, $\bar{x} = 1.8$ and $|x_1 - x_2|/2 = 0.6$, so the margin is $12.706 \times 0.6 = 7.62$. Two observations locate the mean of extra sleep only to within several hours either way. The ten patients together gave a margin of 0.88.

**Problem 3 (the rotation by hand).** *For the first three sleep differences, 1.2, 2.4 and 1.3 hours, compute the rotated coordinates $w = Qx$ with Helmert's matrix for $n = 3$. Verify that $w_1 = \sqrt{3}\,\bar{x}$, that $w_2^2 + w_3^2$ is the sum of squared deviations, and that the rotation preserves the squared length.*

*Solution.* All three hold: $w = (2.829, -0.849, 0.408)$, and $w_2^2 + w_3^2 = 0.8867 = \sum_i (x_i - \bar{x})^2$. The rows of $Q$ are $(1, 1, 1)/\sqrt{3}$, $(1, -1, 0)/\sqrt{2}$ and $(1, 1, -2)/\sqrt{6}$, so

$$w_1 = \frac{1.2 + 2.4 + 1.3}{\sqrt{3}} = \frac{4.9}{\sqrt{3}} = 2.829, \qquad w_2 = \frac{1.2 - 2.4}{\sqrt{2}} = -0.849, \qquad w_3 = \frac{1.2 + 2.4 - 2.6}{\sqrt{6}} = 0.408.$$

The mean is $\bar{x} = 4.9/3 = 1.6333$, and $\sqrt{3} \times 1.6333 = 2.829 = w_1$. The deviations from the mean are $-0.4333$, $0.7667$ and $-0.3333$, with squares summing to $0.1878 + 0.5878 + 0.1111 = 0.8867$. On the other side, $w_2^2 + w_3^2 = 0.7200 + 0.1667 = 0.8867$. For the length, $w_1^2 + w_2^2 + w_3^2 = 8.0033 + 0.8867 = 8.89$ and $1.2^2 + 2.4^2 + 1.3^2 = 1.44 + 5.76 + 1.69 = 8.89$. The sample variance of the three differences is therefore $0.8867/2 = 0.4433$, computed from the two coordinates that do not carry the mean.

**Problem 4 (an interval for the standard deviation).** *Assuming the ten sleep differences are a normal sample, use fact 2 to find a 95% confidence interval for the population standard deviation $\sigma$ of the differences.*

*Solution.* The interval is $[0.846, 2.245]$ hours. By fact 2, $V = (n-1)S^2/\sigma^2$ is $\chi^2_9$, whatever $\sigma$ is, so $V$ is a pivot for $\sigma$. Let $a$ and $b$ be the points with probability 0.025 below and 0.975 below under the $\chi^2_9$ distribution. The script finds $a = 2.700$ and $b = 19.023$ from the distribution function. Then

$$P\left(a \le \frac{(n-1)S^2}{\sigma^2} \le b\right) = 0.95.$$

Taking reciprocals reverses the inequalities, and multiplying by $(n-1)S^2 > 0$ gives the same event as

$$\frac{(n-1)S^2}{b} \le \sigma^2 \le \frac{(n-1)S^2}{a}.$$

For the sleep data $(n-1)s^2 = 13.616$, the sum of squared deviations. So the interval for $\sigma^2$ is $[13.616/19.023,\ 13.616/2.700] = [0.716, 5.042]$, and taking square roots, $[0.846, 2.245]$ for $\sigma$. The interval is not symmetric about $s = 1.230$, because the chi-squared distribution is skewed to the right. It is also wide: ten differences determine the standard deviation only to within a factor of about 2.7 from one end to the other. That is the uncertainty in $s$ that the $t$ critical value pays for, and the reason [[one-sided-confidence-bounds-and-sample-size|One-Sided Confidence Bounds and Sample Size]] treats a planning value of $\sigma$ from a small study with caution. Its exactness depends on the normality of the differences, more heavily than the $t$ interval's does. The variance of $S^2$ depends on the population's kurtosis ([[one-sided-confidence-bounds-and-sample-size|One-Sided Confidence Bounds and Sample Size]] gives the formula), and the chi-squared interval allows only for the variance that a normal population gives. For a population with heavier tails than the normal, $S^2$ varies more than that at every sample size, so a larger sample does not repair the interval as it repairs the $t$ interval. This article's simulations checked the $t$ interval against non-normal populations, not this one.

## What we have learned

Replacing $\sigma$ by $s$ looks harmless, but for small samples it costs real coverage, because $s$ itself varies. Student's repair keeps the form of the interval and changes only the critical value, taking it from the $t$ distribution with $n - 1$ degrees of freedom. That distribution follows from three facts about normal samples: the mean is normal, the scaled variance is chi-squared, and the two are independent. One rotation of the sample proves all three. The same facts explain the divisor $n - 1$, and their failure for skewed data explains where the $t$ interval breaks down.

The same pivot appears wherever a mean is divided by its estimated standard error. The interval for a regression slope in [[simple-linear-regression|Simple Linear Regression]] uses $t$ with $n - 2$ degrees of freedom, because two coefficients are estimated. The two-sample intervals of [[two-sample-t-test|The Two-Sample t-Test]] use $n_1 + n_2 - 2$, by adding two chi-squared variables. And the ratio of two independent chi-squared variables, each over its degrees of freedom, gives the $F$ distribution of [[one-way-anova|One-Way Analysis of Variance]].

Two matters remain within this topic: a bound for questions with only one interesting direction, such as how much sleep the drug adds at the least, and the number of patients a new trial would need for a narrower interval. [[one-sided-confidence-bounds-and-sample-size|One-Sided Confidence Bounds and Sample Size]] derives both.

## In Python

scipy provides the $t$ quantiles and, through its one-sample test, the interval itself.

```python
import numpy as np
from scipy import stats

d = np.array([1.2, 2.4, 1.3, 1.3, 0.0, 1.0, 1.8, 0.8, 4.6, 1.4])
n, dbar, s = len(d), d.mean(), d.std(ddof=1)   # ddof=1: divisor n - 1
se = s / np.sqrt(n)
t = stats.t.ppf(0.975, df=n - 1)
print(round(dbar, 3), round(s, 4), round(t, 4))   # 1.58 1.23 2.2622
print(dbar - t * se, dbar + t * se)              # about 0.700 and 2.460

res = stats.ttest_1samp(d, popmean=0)
print(res.confidence_interval(0.95))             # the same interval
```

NumPy's `std` divides by $n$ unless told otherwise; `ddof=1` gives the sample standard deviation. Every number in this article is computed by `tools/experiments/applied-statistics/confidence-intervals-for-a-mean.py` in the site's repository, which implements the $t$ distribution directly and is checked against scipy 1.17.1.

## References

- Casella, G., and Berger, R. L. (2002). *Statistical Inference* (2nd ed.). Duxbury. The chapters "Multiple Random Variables" (independence, joint densities and transformations of random vectors) and "Properties of a Random Sample" (the convolution formula; the mean and variance of a normal sample).
- Cushny, A. R., and Peebles, A. R. (1905). The action of optical isomers. II. Hyoscines. *The Journal of Physiology*, 32(5–6), 501–510.
- Geary, R. C. (1936). The distribution of "Student's" ratio for non-normal samples. *Supplement to the Journal of the Royal Statistical Society*, 3(2), 178–184.
- Lukacs, E. (1942). A characterization of the normal distribution. *The Annals of Mathematical Statistics*, 13(1), 91–93.
- NIST/SEMATECH. *e-Handbook of Statistical Methods*, §1.3.5.2 (Confidence limits for the mean), §1.3.6.6.4 (t distribution), §1.3.6.7.2 (Critical values of the Student's t distribution) and §7.1.4 (What are confidence intervals?). National Institute of Standards and Technology. https://www.itl.nist.gov/div898/handbook/
- Pagano, M., Gauvreau, K., and Mattie, H. (2022). *Principles of Biostatistics* (3rd ed.). CRC Press. The course text.
- Senn, S., and Richardson, W. (1994). The first t-test. *Statistics in Medicine*, 13(8), 785–803.
- Student (1908). The probable error of a mean. *Biometrika*, 6(1), 1–25.
- Trkulja, V., and Hrabač, P. (2020). The role of t test in beer brewing. *Croatian Medical Journal*, 61(1), 69–72.
