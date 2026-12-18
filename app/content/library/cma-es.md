---
title: CMA-ES
summary: The covariance matrix adaptation evolution strategy as specified in Hansen's tutorial. Sampling from a multivariate normal distribution, weighted recombination, cumulative step-size adaptation, the rank-one and rank-μ covariance updates, default parameters, invariance and the link to the inverse Hessian, restarts with increasing population, and a seeded implementation measured on standard test functions and against a binary genetic algorithm.
tags: evolutionary computation, evolution strategies, CMA-ES, continuous optimization, covariance matrix adaptation
parent: evolution-strategies
---

CMA-ES samples $\lambda$ points $\mathbf{m} + \sigma\mathbf{y}$ with $\mathbf{y} \sim \mathcal{N}(\mathbf{0}, \mathbf{C})$ and, from their ranking alone, moves the mean by weighted recombination, sets $\sigma$ by cumulative step-size adaptation, and adapts $\mathbf{C}$ by rank-one and rank-$\mu$ updates, with the defaults of Hansen's (2016) tutorial. On a convex quadratic the target shape is the inverse Hessian up to a factor. In 30 seeded runs in ten dimensions, the implementation here reached $f \le 10^{-8}$ in a median of 1,344 evaluations on the sphere, 5,628 on an ellipsoid with condition number $10^6$ (residual condition number 3.14), 5,519 on the rotated ellipsoid, and 5,991 on Rosenbrock's function (29 of 30 runs). A run is a local search: on ten-dimensional Rastrigin no default run succeeded, and IPOP restarts with doubling populations solved 28 of 30.

Return to the ellipsoid of the [[evolution-strategies|evolution strategies]] topic, $f(\mathbf{x}) = \sum_{i=1}^{10} 10^{6(i-1)/9} x_i^2$, whose axes differ in curvature by a factor of a million. With one step size for every coordinate, a search must choose between steps small enough for the steepest axis and steps large enough for the flattest. The [[one-fifth-success-rule|1/5 success rule]] never solved it. [[mu-lambda-selection-and-self-adaptation|Self-adaptation]] with ten step sizes did, but only because the ellipsoid's axes line up with the coordinates. Rotate it, and the search needs a mutation distribution shaped like the function's contour lines in whatever direction they lie. Can a search learn that shape from nothing but the ranking of its samples?

The **covariance matrix adaptation evolution strategy** (CMA-ES) does. It samples candidate solutions from a [[multivariate-normal-distribution|multivariate normal distribution]]. From the ranking of the samples it adapts the distribution's mean, its overall step size, and its full covariance matrix. On the ellipsoid, the implementation below needs a median of 5,628 evaluations to reach $f \le 10^{-8}$, and 5,519 when the same ellipsoid is rotated at random. Hansen and Ostermeier (1996, 2001) introduced the algorithm, and Hansen, Müller, and Koumoutsakos (2003) added the rank-$\mu$ update. This article follows the formulation and default parameters of Hansen's tutorial (Hansen, 2016), whose Appendix A is the reference specification. It assumes the $(\mu/\rho, \lambda)$ notation, intermediate recombination and cumulative step-size adaptation from [[mu-lambda-selection-and-self-adaptation|plus and comma selection and self-adaptation]]. The family's history is in [[history-of-evolutionary-computation|the history of evolutionary computation]].

First we sample and recombine, and see why the weights reduce variance by a factor called $\mu_{\text{eff}}$. Then we add CMA-ES's form of step-size control and the two covariance updates, and follow one generation by hand in two dimensions. Next we explain why the learned matrix approaches the inverse Hessian, and measure what each update contributes. Finally we look at restarts, benchmarks, and a comparison with the binary GA of the course assignment.

## Sampling

Each generation $g$ draws $\lambda$ new points:

$$\mathbf{x}_k = \mathbf{m} + \sigma \mathbf{y}_k, \qquad \mathbf{y}_k \sim \mathcal{N}(\mathbf{0}, \mathbf{C}), \qquad k = 1, \dots, \lambda.$$

The three parameters of the distribution are these:

- $\mathbf{m} \in \mathbb{R}^n$, the mean, the current best guess at the optimum;
- $\sigma > 0$, the overall step size;
- $\mathbf{C}$, a symmetric positive definite $n \times n$ covariance matrix, which sets the distribution's shape.

The sample is $\mathcal{N}(\mathbf{m}, \sigma^2 \mathbf{C})$. To draw it, CMA-ES uses the eigendecomposition $\mathbf{C} = \mathbf{B}\mathbf{D}^2\mathbf{B}^\top$. The columns of the orthogonal matrix $\mathbf{B}$ are the eigenvectors of $\mathbf{C}$, and the diagonal matrix $\mathbf{D}$ holds the square roots of its eigenvalues. A vector $\mathbf{z} \sim \mathcal{N}(\mathbf{0}, \mathbf{I})$ of independent standard normal numbers becomes $\mathbf{y} = \mathbf{B}\mathbf{D}\mathbf{z}$: $\mathbf{D}$ stretches the sphere along the coordinate axes, and $\mathbf{B}$ rotates the result. The surfaces of equal density are ellipsoids whose principal axes are the eigenvectors (Hansen, 2016, §0.2). For the rotated ellipsoid, the ideal $\mathbf{B}$ holds the directions of its axes and the ideal $\mathbf{D}$ the relative lengths of its contour's axes, up to a common factor (the section on the inverse Hessian below makes this precise). The rest of the algorithm is about learning them.

## Selection and weighted recombination

The $\lambda$ points are ranked by $f$, and $\mathbf{x}_{i:\lambda}$ denotes the $i$-th best. The new mean is a weighted average of the best $\mu$:

$$\mathbf{m} \leftarrow \sum_{i=1}^{\mu} w_i \mathbf{x}_{i:\lambda}, \qquad w_1 \ge w_2 \ge \dots \ge w_\mu > 0, \qquad \sum_{i=1}^{\mu} w_i = 1.$$

This is truncation selection followed by weighted intermediate recombination. In the notation of [[mu-lambda-selection-and-self-adaptation|comma selection]] it is a $(\mu/\mu_W, \lambda)$ scheme, and the parents are discarded every generation. The defaults set $\mu = \lfloor \lambda/2 \rfloor$ and $w_i \propto \ln\frac{\lambda+1}{2} - \ln i$. For $n = 10$, $\lambda = 10$ and $\mu = 5$, the raw values $\ln 5.5 - \ln i$ are 1.705, 1.012, 0.606, 0.318 and 0.095, which normalize to

$$w = (0.456,\ 0.271,\ 0.162,\ 0.085,\ 0.026).$$

The quantity that governs how much information the average carries is the **variance effective selection mass**,

$$\mu_{\text{eff}} = \frac{1}{\sum_{i=1}^{\mu} w_i^2},$$

which lies between 1 and $\mu$ and equals $\mu$ for equal weights. Averaging $\mu$ independent samples with these weights reduces their variance by a factor of $\mu_{\text{eff}}$ (Hansen, 2016, §2).

**Example ($\mu_{\text{eff}}$ for the five default weights).** For the five unequal weights above, $\mu_{\text{eff}} = 3.167$, between 1 and 5. The squares of the weights, computed from the unrounded weights, are 0.2082, 0.0733, 0.0263, 0.0073 and 0.0007. Their sum is 0.3157, and its reciprocal, taken before rounding, is 3.167. The first weight carries almost half the total, so the average behaves like about three equally weighted samples, not five.

Why does the variance shrink by exactly that factor? The reason is one line of algebra. If selection carried no information, the selected steps $\mathbf{y}_{i:\lambda}$ would be independent draws from $\mathcal{N}(\mathbf{0}, \mathbf{C})$, and the covariance of their weighted sum would be

$$\mathrm{Cov}\Bigl(\sum_{i=1}^{\mu} w_i \mathbf{y}_{i:\lambda}\Bigr) = \sum_{i=1}^{\mu} w_i^2\, \mathbf{C} = \frac{\mathbf{C}}{\mu_{\text{eff}}}.$$

The first equality holds because independent draws have zero covariance with one another, so only the terms $w_i^2\,\mathrm{Cov}(\mathbf{y}_{i:\lambda}) = w_i^2\mathbf{C}$ remain. So $\sqrt{\mu_{\text{eff}}}$ times the weighted mean step has the same distribution as a single step. The normalizing constants of both evolution paths below use exactly this factor. With equal weights the average of $\mu$ steps would have variance $\mathbf{C}/\mu$. The decreasing weights trade some of that averaging for a stronger emphasis on the best samples. $\mu_{\text{eff}}$ is the number of equally weighted samples that would give the same variance.

Only the ranking of the $\lambda$ values enters the algorithm, never the values themselves. That is the source of the first of its invariances, discussed below. The mean now moves, and the next section sets how far the next generation's samples reach from it.

## Step-size control: the evolution path $p_\sigma$

Covariance adaptation alone cannot set the overall step length well, for two reasons Hansen (2016, §4) gives:

- the optimal step size depends on $\mu_{\text{eff}}$ in a way the covariance update does not capture;
- the covariance learning rates are too small to change the scale as fast as progress on a simple function such as the sphere requires.

CMA-ES therefore controls $\sigma$ separately, by **cumulative step-size adaptation** (CSA). [[mu-lambda-selection-and-self-adaptation|Plus and comma selection and self-adaptation]] gives its reasoning: steps of the mean that keep pointing the same way call for a larger $\sigma$, steps that cancel call for a smaller one. What changes in CMA-ES is that the steps must first be stripped of the distribution's shape. The **evolution path** accumulates them with exponential smoothing,

$$\mathbf{p}_\sigma \leftarrow (1 - c_\sigma)\mathbf{p}_\sigma + \sqrt{c_\sigma(2 - c_\sigma)\mu_{\text{eff}}}\; \mathbf{C}^{-1/2} \langle \mathbf{y} \rangle_w, \qquad \langle \mathbf{y} \rangle_w = \sum_{i=1}^{\mu} w_i \mathbf{y}_{i:\lambda},$$

where $\langle \mathbf{y} \rangle_w = (\mathbf{m}_{\text{new}} - \mathbf{m}_{\text{old}})/\sigma$ is the step of the mean without the step size, and $\mathbf{C}^{-1/2} = \mathbf{B}\mathbf{D}^{-1}\mathbf{B}^\top$ is the inverse of the symmetric square root of $\mathbf{C}$ ([[covariance-matrices-and-quadratic-forms|Covariance Matrices and Quadratic Forms]], Theorem 3). The factor $\mathbf{C}^{-1/2}$ removes the shape of the distribution: if $\mathbf{y}$ has covariance $\mathbf{C}$, then $\mathbf{C}^{-1/2}\mathbf{y}$ has covariance $\mathbf{C}^{-1/2}\,\mathbf{C}\,\mathbf{C}^{-1/2} = \mathbf{I}$. Without it, a step along a long axis of $\mathbf{C}$ would look long, and $\sigma$ would grow for the wrong reason; with it, the path's expected length does not depend on its direction. The constant $\sqrt{c_\sigma(2-c_\sigma)\mu_{\text{eff}}}$ is chosen so that, under random selection, $\mathbf{p}_\sigma \sim \mathcal{N}(\mathbf{0}, \mathbf{I})$. The step size is then compared with that reference:

$$\sigma \leftarrow \sigma \exp\!\left(\frac{c_\sigma}{d_\sigma}\left(\frac{\lVert \mathbf{p}_\sigma \rVert}{\mathrm{E}\lVert \mathcal{N}(\mathbf{0}, \mathbf{I}) \rVert} - 1\right)\right),$$

with $\mathrm{E}\lVert \mathcal{N}(\mathbf{0}, \mathbf{I}) \rVert = \sqrt{2}\,\Gamma(\frac{n+1}{2})/\Gamma(\frac{n}{2}) \approx \sqrt{n}\,(1 - \frac{1}{4n} + \frac{1}{21n^2})$, which is 3.084 for $n = 10$. A path longer than expected increases $\sigma$, and a shorter one decreases it. The damping $d_\sigma \approx 1$ limits the change per generation. Under random selection the update leaves $\ln \sigma$ unbiased once the path has reached its stationary distribution $\mathcal{N}(\mathbf{0}, \mathbf{I})$, shown next. The expected value of $\lVert \mathbf{p}_\sigma \rVert / \mathrm{E}\lVert \mathcal{N}(\mathbf{0}, \mathbf{I}) \rVert - 1$, and with it the expected change of $\ln\sigma$, is then zero (Hansen, 2016, §4). Started from $\mathbf{p}_\sigma = \mathbf{0}$, the path needs a few multiples of $1/c_\sigma$ generations to get there, and until then it is shorter and $\sigma$ drifts down slightly. Unbiasedness guards against both divergence and premature convergence when selection carries little information (Hansen, 2016, §5).

**Where the normalizing constant comes from.** Here is the idea in one sentence: pick the constant so that the smoothed path has exactly the variance of one standard normal step when selection is random. The formal version follows. Under random selection, $\mathbf{C}^{-1/2}\langle \mathbf{y} \rangle_w$ is normal with covariance $\mathbf{I}/\mu_{\text{eff}}$, by the variance calculation above, and it is independent from one generation to the next. Write the update as $\mathbf{p} \leftarrow (1 - c)\mathbf{p} + a\,\boldsymbol{\xi}$ with $\boldsymbol{\xi} \sim \mathcal{N}(\mathbf{0}, \mathbf{I}/\mu_{\text{eff}})$. If $\mathbf{p}$ has covariance $v\mathbf{I}$, the new path has covariance $\bigl((1 - c)^2 v + a^2/\mu_{\text{eff}}\bigr)\mathbf{I}$. The stationary value solves $v = (1 - c)^2 v + a^2/\mu_{\text{eff}}$, so
$$v = \frac{a^2}{\mu_{\text{eff}}\,\bigl(1 - (1 - c)^2\bigr)} = \frac{a^2}{\mu_{\text{eff}}\, c\,(2 - c)},$$
and $v = 1$ exactly when $a = \sqrt{c(2 - c)\mu_{\text{eff}}}$. The path then has the distribution $\mathcal{N}(\mathbf{0}, \mathbf{I})$ whenever selection is random, and its length can be compared with $\mathrm{E}\lVert \mathcal{N}(\mathbf{0}, \mathbf{I}) \rVert$ without any further calibration. Any other starting value approaches it, since the recursion gives $v_{\text{new}} - 1 = (1 - c)^2 (v - 1)$ when $a^2 = c(2 - c)\mu_{\text{eff}}$.

Two later constants come from the same calculation.

- **The second path.** The path $\mathbf{p}_c$ below accumulates $\langle \mathbf{y} \rangle_w$ itself, which under random selection has covariance $\mathbf{C}/\mu_{\text{eff}}$. Treat $\mathbf{C}$ as fixed over the path's horizon, which is an approximation, since $\mathbf{C}$ changes slowly. If $\mathbf{p}_c$ has covariance $v\mathbf{C}$ and the update is $\mathbf{p}_c \leftarrow (1 - c_c)\mathbf{p}_c + a\,\langle \mathbf{y} \rangle_w$, the new covariance is $\bigl((1 - c_c)^2 v + a^2/\mu_{\text{eff}}\bigr)\mathbf{C}$. That is the equation above with $c_c$ in place of $c$, so $v = 1$ exactly when $a = \sqrt{c_c(2 - c_c)\mu_{\text{eff}}}$. The second path then has covariance $\mathbf{C}$ under random selection.
- **The factor in $h_\sigma$.** Start from $\mathbf{p}_\sigma = \mathbf{0}$, so $v_0 = 0$, and apply $v_g - 1 = (1 - c_\sigma)^2 (v_{g-1} - 1)$ $g$ times: $v_g = 1 - (1 - c_\sigma)^{2g}$. After $g$ generations of random selection the path's expected squared length is $n\,(1 - (1 - c_\sigma)^{2g})$, not yet $n$. Dividing $\lVert \mathbf{p}_\sigma \rVert$ by $\sqrt{1 - (1 - c_\sigma)^{2g}}$, as the indicator $h_\sigma$ below does, corrects for the short history.

**Example (random selection).** Replace selection with random numbers, so that the ranking carries no information about $f$. The path ratio then hovers around 1, by construction, but $\sigma$ does not stay put: an unbiased update of $\ln \sigma$ is a random walk, and a random walk wanders. The bottom panel of the figure shows both.

{{figure: path-length.svg | The length of the step-size path relative to its expected length under random selection, for CMA-ES in ten dimensions. Top, on the sphere: notice that, started with a reasonable step size, the path stays shorter than random (about 0.7), because successive steps partly cancel as the mean closes in on the optimum, and the step size shrinks steadily. Started with a step size a thousand times too small, successive steps point the same way, the path grows to about twice its random length, and the step size grows until, after about 40 generations, it is large enough and the path drops to the same level as the other run. Bottom: with selection replaced by random numbers, the path ratio fluctuates around 1 and the logarithm of the step size performs an undirected random walk.}}

The script `tools/experiments/evolution/cmaes_components.py` measured these traces.

- **Sphere, $\sigma_0 = 1.2$.** The ratio $\lVert \mathbf{p}_\sigma \rVert / \mathrm{E}\lVert \mathcal{N}(\mathbf{0}, \mathbf{I}) \rVert$ averaged 0.701 over generations 21 to 150. $\sigma$ fell from 1.2 to 0.047 after 50 generations and $6.5 \times 10^{-5}$ after 150, in step with the distance to the optimum.
- **Sphere, $\sigma_0 = 0.0012$.** The ratio passed 1.4 in the third generation and reached 1.9 by the tenth. $\sigma$ grew tenfold by generation 16 and peaked at 0.56 in generation 39.
- **Random selection.** Over generations 50 to 1,000 the ratio averaged 1.009, with 90% of values between 0.64 and 1.39. Meanwhile $\log_{10}\sigma$ wandered, from 0.08 at the start to 1.50 after 500 generations and 1.41 after 1,000.

"Unbiased" does not mean "stationary". The rule has no preferred step size of its own; it only reacts to what selection does to the path. Hansen and Ostermeier (2001) name the two ideas behind it, and behind CMA as a whole: derandomization, adapting the distribution so as to favor previously selected mutation steps, and cumulation, using an evolution path rather than single steps. This is the main difference from the step-size rules of the earlier articles in this topic. The 1/5 rule measures success rates, and self-adaptation mutates step sizes along with the individuals that carry them. CSA does neither: given the sampled points, the new step size is a deterministic function of the selected steps. The same two ideas now shape the covariance matrix.

## Covariance matrix adaptation

### The rank-μ update

Suppose $\sigma = 1$ for the moment. A natural idea is to re-estimate the covariance from the selected points. Estimation of distribution algorithms such as EMNA do this with the variance of the selected points around their own mean. CMA-ES instead measures the selected *steps* from the old mean, so that sampling from the result tends to reproduce the steps that were selected:

$$\mathbf{C}_\mu = \sum_{i=1}^{\mu} w_i\, \mathbf{y}_{i:\lambda} \mathbf{y}_{i:\lambda}^\top, \qquad \mathbf{y}_{i:\lambda} = \frac{\mathbf{x}_{i:\lambda} - \mathbf{m}_{\text{old}}}{\sigma}.$$

The difference matters. On a linear function, the variance of the selected points around their own mean shrinks geometrically in the direction of improvement. A search built on it is highly susceptible to premature convergence. The variance of the selected steps instead grows in that direction (Hansen, 2016, §3.1, Fig. 3).

A single generation of a small population cannot estimate a full covariance matrix reliably. Hansen (2016, §3.1) reports that for one generation's estimate $\mathbf{C}_\mu$ to have a condition number below ten on the sphere, $\mu_{\text{eff}}$ must be about $10n$. The **rank-μ update** therefore blends each generation's estimate into the old matrix with a small learning rate $c_\mu$:

$$\mathbf{C} \leftarrow (1 - c_\mu)\mathbf{C} + c_\mu \sum_{i=1}^{\mu} w_i\, \mathbf{y}_{i:\lambda} \mathbf{y}_{i:\lambda}^\top.$$

Each generation multiplies the weight of everything already in $\mathbf{C}$ by $1 - c_\mu$. After $1/c_\mu$ generations the weight is $(1 - c_\mu)^{1/c_\mu} \approx e^{-1}$ for small $c_\mu$ (0.364 for the default $c_\mu = 0.02355$ of $n = 10$), so information older than about $1/c_\mu$ generations has decayed to about 37% of its original weight. The name refers to the rank of the added sum, $\min(\mu, n)$. One piece of information is still missing from it.

### The rank-one update and the evolution path $p_c$

The outer product $\mathbf{y}\mathbf{y}^\top$ equals $(-\mathbf{y})(-\mathbf{y})^\top$, so the rank-μ update discards the sign of each step. Whether the search went up or down a valley makes no difference to it. A second evolution path restores that information by summing successive steps of the mean,

$$\mathbf{p}_c \leftarrow (1 - c_c)\mathbf{p}_c + h_\sigma \sqrt{c_c(2-c_c)\mu_{\text{eff}}}\; \langle \mathbf{y} \rangle_w,$$

and the **rank-one update** adds $c_1 \mathbf{p}_c \mathbf{p}_c^\top$ to the covariance matrix. If the mean keeps moving in the same direction, the steps add up and $\mathbf{p}_c$ grows by a factor of up to $\sqrt{(2 - c_c)/c_c}$ (Hansen, 2016, eq. 29, who writes it as approximately $1/\sqrt{c_c}$; for small $c_c$ it is closer to $\sqrt{2/c_c}$). To see where the factor comes from, suppose $\langle \mathbf{y} \rangle_w$ were the same vector in every generation and $h_\sigma = 1$. The path settles where $\mathbf{p}_c = (1 - c_c)\mathbf{p}_c + \sqrt{c_c(2 - c_c)\mu_{\text{eff}}}\,\langle \mathbf{y} \rangle_w$, that is at

$$\mathbf{p}_c = \frac{\sqrt{c_c(2 - c_c)\mu_{\text{eff}}}}{c_c}\,\langle \mathbf{y} \rangle_w = \sqrt{\frac{2 - c_c}{c_c}}\;\sqrt{\mu_{\text{eff}}}\,\langle \mathbf{y} \rangle_w.$$

A single step, normalized as in the variance calculation above, is $\sqrt{\mu_{\text{eff}}}\,\langle \mathbf{y} \rangle_w$. The path is longer by $\sqrt{(2 - c_c)/c_c}$, which is between $1/\sqrt{c_c}$ and $\sqrt{2/c_c}$ and equals 2.40 for $c_c = 0.2950$, the default for $n = 10$. The distribution then stretches along that direction faster than the learning rate alone would allow. With $1/c_c$ between $\sqrt{n}$ and $n/2$, the number of evaluations needed to learn a single long axis becomes $O(n)$, despite a learning rate $c_1 \approx 2/n^2$ (Hansen, 2016, §3.3.2). Unlike $\mathbf{p}_\sigma$, this path is not normalized by $\mathbf{C}^{-1/2}$, because it is meant to carry the shape.

The indicator $h_\sigma$ is 1 unless $\lVert \mathbf{p}_\sigma \rVert$ is unusually large. Specifically, it is 0 when $\lVert \mathbf{p}_\sigma \rVert / \sqrt{1 - (1 - c_\sigma)^{2g}} \ge (1.4 + \frac{2}{n+1})\, \mathrm{E}\lVert \mathcal{N}(\mathbf{0}, \mathbf{I}) \rVert$ after $g$ generations. A long $\mathbf{p}_\sigma$ means the step size is far too small, for instance at the start of a run on a nearly linear slope. Stalling $\mathbf{p}_c$ then prevents the covariance matrix from growing too fast along that slope.

### The combined update

The full update combines both terms (Hansen, 2016, eq. 47, here with positive weights only):

$$\mathbf{C} \leftarrow \bigl(1 + c_1\delta(h_\sigma) - c_1 - c_\mu\bigr)\mathbf{C} + \underbrace{c_1 \mathbf{p}_c \mathbf{p}_c^\top}_{\text{rank one}} + \underbrace{c_\mu \sum_{i=1}^{\mu} w_i\, \mathbf{y}_{i:\lambda}\mathbf{y}_{i:\lambda}^\top}_{\text{rank }\mu},$$

where $\delta(h_\sigma) = (1 - h_\sigma)c_c(2 - c_c)$ makes up for the variance lost when $h_\sigma = 0$. In that case the path update is only $\mathbf{p}_c \leftarrow (1 - c_c)\mathbf{p}_c$. By the calculation of the normalizing constants, a path with covariance $\mathbf{C}$ then has covariance $(1 - c_c)^2\mathbf{C}$, short of $\mathbf{C}$ by $\bigl(1 - (1 - c_c)^2\bigr)\mathbf{C} = c_c(2 - c_c)\mathbf{C}$. The rank-one term $c_1\mathbf{p}_c\mathbf{p}_c^\top$ is short by $c_1 c_c(2 - c_c)\mathbf{C}$ on average, which is exactly the extra $c_1\delta(h_\sigma)\mathbf{C}$. The two terms divide the work (Hansen, 2016, §3.4). The rank-μ term uses the whole population efficiently and matters most with large $\lambda$. The rank-one term exploits correlations between generations and matters most with small $\lambda$. The experiments below test that division.

One generation, in order:

1. Sample $\lambda$ points and rank them.
2. Move the mean.
3. Update $\mathbf{p}_\sigma$, using $\mathbf{C}^{-1/2}$ from before the update, and then $\sigma$.
4. Update $\mathbf{p}_c$, then $\mathbf{C}$, and recompute its eigendecomposition.

That leaves a long list of constants: $c_\sigma$, $d_\sigma$, $c_c$, $c_1$, $c_\mu$. Does the user have to tune them?

## Default parameters

No. Only the initial mean and step size depend on the problem. Hansen (2016, App. A, fn. 1) suggests drawing the initial mean uniformly from the search interval $[a, b]^n$ when one is known, and setting $\sigma = 0.3(b - a)$. Everything else follows from $n$ (Hansen, 2016, Table 1):

| Parameter | Default | $n = 10$ |
|---|---|---|
| Population size $\lambda$ | $4 + \lfloor 3 \ln n \rfloor$ | 10 |
| Parents $\mu$ | $\lfloor \lambda/2 \rfloor$ | 5 |
| Weights $w_i$ | $\propto \ln\frac{\lambda+1}{2} - \ln i$ | $\mu_{\text{eff}} = 3.167$ |
| Mean learning rate $c_m$ | 1 | 1 |
| $c_\sigma$ | $\frac{\mu_{\text{eff}} + 2}{n + \mu_{\text{eff}} + 5}$ | 0.2844 |
| $d_\sigma$ | $1 + 2\max\bigl(0, \sqrt{\frac{\mu_{\text{eff}} - 1}{n+1}} - 1\bigr) + c_\sigma$ | 1.2844 |
| $c_c$ | $\frac{4 + \mu_{\text{eff}}/n}{n + 4 + 2\mu_{\text{eff}}/n}$ | 0.2950 |
| $c_1$ | $\frac{2}{(n + 1.3)^2 + \mu_{\text{eff}}}$ | 0.01528 |
| $c_\mu$ | $\min\Bigl(1 - c_1,\ \frac{2(\mu_{\text{eff}} - 2 + 1/\mu_{\text{eff}} + 1/4)}{(n+2)^2 + \mu_{\text{eff}}}\Bigr)$ | 0.02355 |

The population grows only logarithmically: $\lambda$ is 6 for $n = 2$ and 17 for $n = 100$. The learning rates for $\mathbf{C}$ shrink roughly as $1/n^2$, reflecting the $n(n+1)/2$ parameters of the covariance matrix. Hansen does not recommend changing these settings, with two exceptions. Increasing $\lambda$ tends to make the search more global at some cost in speed, and lowering the covariance learning rates may help on noisy functions.

Since 2016 the tutorial's default also gives the worse half of the population negative weights in the covariance update. This idea, **active CMA** (Jastrebski and Arnold, 2006), actively shrinks the variance in directions that produced bad steps. The weights are bounded so that $\mathbf{C}$ stays positive definite. The implementation below omits this, as Hansen's minimal reference implementation `purecma` does, and uses only the $\mu$ positive weights.

## One generation by hand

Ten dimensions are too many to follow by hand, so we shrink the topic's ellipsoid to two and rotate it. Take the ellipse

$$f(\mathbf{x}) = u^2 + 100\,v^2, \qquad u = x_1\cos 30^\circ + x_2 \sin 30^\circ, \quad v = -x_1 \sin 30^\circ + x_2 \cos 30^\circ.$$

Its long axis points at 30°, and its curvature differs by a factor of 100 between its axes, so the ideal distribution has an axis ratio of $\sqrt{100} = 10$. Start at $\mathbf{m} = (-2, 2)$, where $f = 746.9461$, with $\sigma = 1$ and $\mathbf{C} = \mathbf{I}$. The script `tools/experiments/evolution/cmaes_2d.py` prints every value below (rounded to four decimals unless stated). The demo further down performs the same arithmetic with the same random numbers (seed 1).

**Parameters for $n = 2$.** $\lambda = 4 + \lfloor 3 \ln 2 \rfloor = 6$ and $\mu = 3$. The raw weights $\ln 3.5 - \ln i$ are 1.2528, 0.5596 and 0.1542, which normalize to $w = (0.6370, 0.2846, 0.0784)$, so $\mu_{\text{eff}} = 1/\sum w_i^2 = 2.0286$. From the formulas of the table: $c_\sigma = 0.4462$, $d_\sigma = 1.4462$, $c_c = 0.6246$, $c_1 = 0.1548$, $c_\mu = 0.0856$, and $\mathrm{E}\lVert \mathcal{N}(\mathbf{0}, \mathbf{I}) \rVert \approx 1.2543$ (exactly $\sqrt{\pi/2} = 1.2533$ in two dimensions). The learning rates are large because a $2 \times 2$ covariance matrix has only three entries to learn.

**Sample and rank.** Since $\mathbf{C} = \mathbf{I}$, each step $\mathbf{y}_k$ equals its standard normal vector $\mathbf{z}_k$, and $\mathbf{x}_k = \mathbf{m} + \mathbf{y}_k$:

| $k$ | $\mathbf{y}_k$ | $\mathbf{x}_k$ | $f(\mathbf{x}_k)$ (3 decimals) | Rank |
|---|---|---|---|---|
| 1 | (1.4043, 1.2158) | (−0.5957, 3.2158) | 951.531 | 5 |
| 2 | (−0.5104, −0.2518) | (−2.5104, 1.7482) | 768.514 | 4 |
| 3 | (1.0528, −1.0995) | (−0.9472, 0.9005) | 157.252 | **1** |
| 4 | (−0.4499, 0.4259) | (−2.4499, 2.4259) | 1106.957 | 6 |
| 5 | (1.0567, 0.1075) | (−0.9433, 2.1075) | 527.574 | **2** |
| 6 | (0.2979, −0.2653) | (−1.7021, 1.7347) | 554.195 | **3** |

**Move the mean.** The weighted step of the three best is
$$\langle \mathbf{y} \rangle_w = 0.6370\,\mathbf{y}_3 + 0.2846\,\mathbf{y}_5 + 0.0784\,\mathbf{y}_6 = (0.9947,\ -0.6906),$$
and the new mean is $\mathbf{m} + \sigma\langle \mathbf{y} \rangle_w = (-1.0053,\ 1.3094)$, where $f = 267.8829$. Note that the mean is better than all but the best sample. Averaging has canceled part of the samples' sideways scatter.

**Step-size path and $\sigma$.** With $\mathbf{C} = \mathbf{I}$, $\mathbf{C}^{-1/2}\langle \mathbf{y} \rangle_w = \langle \mathbf{y} \rangle_w$, and the path starts at zero, so $\mathbf{p}_\sigma = \sqrt{c_\sigma(2 - c_\sigma)\mu_{\text{eff}}}\,\langle \mathbf{y} \rangle_w = 1.1859 \times (0.9947, -0.6906) = (1.1797,\ -0.8191)$. Its length is 1.4362, which is 1.1450 times the reference length, so
$$\sigma \leftarrow 1 \times \exp\!\Bigl(\tfrac{0.4462}{1.4462}\,(1.1450 - 1)\Bigr) = 1.0458.$$
One informative step is weak evidence, and the step size grows by under 5%.

**Covariance path.** The test for $h_\sigma$ compares $1.4362/\sqrt{1 - (1 - 0.4462)^2} = 1.7248$ with $(1.4 + 2/3) \times 1.2543 = 2.5922$. The path is not unusually long, so $h_\sigma = 1$ and $\mathbf{p}_c = \sqrt{c_c(2 - c_c)\mu_{\text{eff}}}\,\langle \mathbf{y} \rangle_w = 1.3201 \times \langle \mathbf{y} \rangle_w = (1.3132,\ -0.9117)$.

**Covariance update.** The two matrices to be blended in are
$$\mathbf{p}_c\mathbf{p}_c^\top = \begin{pmatrix} 1.7244 & -1.1972 \\ -1.1972 & 0.8312 \end{pmatrix}, \qquad \sum_{i=1}^{3} w_i\,\mathbf{y}_{i:6}\mathbf{y}_{i:6}^\top = \begin{pmatrix} 1.0308 & -0.7113 \\ -0.7113 & 0.7789 \end{pmatrix},$$
and with $h_\sigma = 1$ the old matrix keeps the weight $1 - c_1 - c_\mu = 0.7596$:
$$\mathbf{C} \leftarrow 0.7596\,\mathbf{I} + \underbrace{\begin{pmatrix} 0.2670 & -0.1853 \\ -0.1853 & 0.1287 \end{pmatrix}}_{c_1\,\mathbf{p}_c\mathbf{p}_c^\top} + \underbrace{\begin{pmatrix} 0.0882 & -0.0609 \\ -0.0609 & 0.0667 \end{pmatrix}}_{c_\mu \sum w_i \mathbf{y}\mathbf{y}^\top} = \begin{pmatrix} 1.1148 & -0.2462 \\ -0.2462 & 0.9549 \end{pmatrix}.$$

**Example (the first long axis is not the valley's).** The valley runs at +30°, but after this one generation the long axis of the new $\mathbf{C}$ points at −36°, close to the direction of the mean's last step (−34.8°). The eigendecomposition shows it. The new matrix has principal axes of length $\sqrt{\lambda_1} = 1.1374$ and $\sqrt{\lambda_2} = 0.8809$, a ratio of 1.29. Its long axis points at −36°, within about a degree of the direction in which the mean just moved (down and to the right). One generation can only say "the last step went this way". The rank-one term contributed about three times as much as the rank-μ term here, for two reasons:

- in two dimensions $c_1$ is larger than $c_\mu$ (0.155 against 0.086);
- $\mathbf{p}_c\mathbf{p}_c^\top$ is also the larger matrix, since after one generation it is $1.3201^2 = 1.74$ times $\langle \mathbf{y} \rangle_w\langle \mathbf{y} \rangle_w^\top$.

**Over more generations.** Continuing the same run, the axis ratio was 2.13 after 5 generations, 4.30 after 20, 8.54 after 30 and 11.15 after 60. By then the long axis pointed at 29.4°, within a degree of the valley, and $f(\mathbf{m})$ was $2.9 \times 10^{-10}$. The mean first reached $f \le 10^{-8}$ in generation 50, after 300 evaluations. Switching parts off slowed it down:

- without the rank-one update, 83 generations;
- without the rank-μ update, 59;
- with $\sigma$ held fixed at 1, also 83, because the covariance matrix then shrinks to do the step size's job, more slowly.

{{figure: snapshots.svg | Six moments of the same run on the rotated ellipse (contours in gray). In each panel the dashed ellipse is the distribution the generation sampled from, the dots are its six samples (orange: the three selected), the solid ellipse is the updated distribution and the green dot its new mean. Notice that early on, the ellipse stretches in the direction the mean is traveling. By generation 25 it has turned to lie along the valley at 30 degrees, with an axis ratio of 8, approaching the ideal 10, and from then on it shrinks while keeping its shape. The last three panels are zoomed in by the factor shown.}}

{{demo: cma-es-2d | CMA-ES on a two-dimensional function, one generation per step. Choose the rotated ellipse, Rosenbrock's function or the sphere; switch off the rank-one update, the rank-μ update or step-size control to see what each contributes; and zoom to follow the distribution once it has shrunk. With seed 1, the first step on the ellipse is the generation worked out above.}}

## Invariance and the inverse Hessian

The two-dimensional run learned the valley's direction from rankings alone. This section says what shape the algorithm learns in general, the inverse Hessian up to a factor, and why its invariances let results on a few test functions carry over to whole classes of others.

CMA-ES behaves identically on whole classes of functions (Hansen, 2016, §5). Beyond translation, it is invariant to:

- **Strictly increasing transformations of $f$.** Only the ranking is used, so minimizing $f$, $f^3$ or $e^f$ gives the same sequence of points.
- **Rotations and reflections of the search space**, provided the initial mean is transformed accordingly.
- **Any invertible linear transformation $\mathbf{A}$ of the search space**, provided the initial covariance matrix is $\mathbf{A}^{-1}(\mathbf{A}^{-1})^\top$ and the initial mean is transformed with it.

In practice the linear invariance holds only after the algorithm has learned the transformation, since it starts from $\mathbf{C} = \mathbf{I}$. That learning is the point of the method. Here is the idea in one sentence: on a quadratic bowl, the right shape is the one that turns the bowl into a sphere. On a convex quadratic $f(\mathbf{x}) = \frac{1}{2}\mathbf{x}^\top \mathbf{H}\mathbf{x}$, the substitution $\mathbf{x} = \mathbf{H}^{-1/2}\mathbf{u}$ turns the ellipsoid into the sphere, since $\frac{1}{2}\mathbf{u}^\top\mathbf{H}^{-1/2}\,\mathbf{H}\,\mathbf{H}^{-1/2}\mathbf{u} = \frac{1}{2}\mathbf{u}^\top\mathbf{u}$. A sample $\mathbf{x} \sim \mathcal{N}(\mathbf{m}, \sigma^2\mathbf{H}^{-1})$ corresponds to $\mathbf{u} = \mathbf{H}^{1/2}\mathbf{x}$, which is normal with mean $\mathbf{H}^{1/2}\mathbf{m}$ and covariance $\sigma^2\,\mathbf{H}^{1/2}\mathbf{H}^{-1}\mathbf{H}^{1/2} = \sigma^2\mathbf{I}$. So sampling with $\mathbf{C} = \mathbf{H}^{-1}$ is equivalent to optimizing the sphere with $\mathbf{C} = \mathbf{I}$. Hansen (2016, §0.4) therefore takes the inverse Hessian, up to a scalar factor, as the target of covariance adaptation. He notes that the intuition and the empirical evidence are strong, but a rigorous proof that it is optimal is missing. Learning it is analogous to what a quasi-Newton method such as BFGS does from gradients, except that CMA-ES uses only rankings of function values.

The script below checks this on the ellipsoid. With Hessian $\mathbf{H} = \mathrm{diag}(2 \cdot 10^{6(i-1)/9})$, the matrix $\mathbf{C}^{1/2}\mathbf{H}\mathbf{C}^{1/2}$ would have condition number 1 if $\mathbf{C}$ were exactly proportional to $\mathbf{H}^{-1}$, and $10^6$ if $\mathbf{C}$ were still the identity. At the end of the 30 runs its median condition number is 3.14 (maximum 4.10). The algorithm has removed all but a factor of about three of the original millionfold ill-conditioning.

**Example (rotating the ellipsoid costs nothing).** The topic page's table gives about 5,600 evaluations for CMA-ES on the axis-parallel ellipsoid. Rotating the ellipsoid at random does not raise the cost: 5,519 evaluations against 5,628, a difference within the spread of the runs. Nothing in the algorithm refers to the coordinate axes, so a rotation changes only which $\mathbf{B}$ it has to learn, not how hard it is to learn it.

{{figure: learned-axes.svg | One run of CMA-ES (seed 0) on the ten-dimensional ellipsoid with condition number one million. Top: the lengths of the ten principal axes of the covariance matrix, each divided by their geometric mean, on a log scale; the triangles at the right mark the spacing of the inverse Hessian's axes, a third of a decade apart. Notice that the axes spread out steadily for about 500 generations. Bottom: while they spread, the best function value falls slowly, and once the ratio of longest to shortest axis approaches 1,000 the run speeds up and finishes in a straight line, like a run on the sphere.}}

The figure shows where the evaluations go. In this run the ratio of the longest to the shortest axis of $\mathbf{C}$ was 2.6 after 50 generations, 34 after 200, 397 after 400, and 802 at generation 546, when the target was reached after 5,460 evaluations. Most of the run is spent learning the shape; only the last hundred or so generations, after the shape is nearly right, converge at the speed the sphere allows.

## Measured behavior

The script `tools/experiments/evolution/cmaes.py` in the site repository implements the algorithm above in about 100 lines of numpy, with the parameters of the table and positive weights only. Each run uses its own seeded generator and starts from $\mathbf{m}_0$ drawn uniformly from $[-2, 2]^{10}$, with $\sigma_0 = 0.3 \times 4 = 1.2$. It counts evaluations until some sampled point has $f \le 10^{-8}$, within a budget of $10^5$. Over seeds 0 to 29:

| Function ($n = 10$) | Runs reaching $10^{-8}$ | Evaluations, median [IQR] | Range |
|---|---|---|---|
| Sphere $\sum x_i^2$ | 30/30 | 1,344 [1,314, 1,379] | 1,180 to 1,451 |
| Ellipsoid, condition $10^6$ | 30/30 | 5,628 [5,469, 5,694] | 5,273 to 5,982 |
| Same ellipsoid, rotated | 30/30 | 5,519 [5,416, 5,746] | 5,080 to 6,015 |
| Rosenbrock | 29/30 | 5,991 [5,625, 6,294] | 4,823 to 7,228 |

The ellipsoid costs about four times as much as the sphere. The difference is the price of learning $\mathbf{C}$, which starts as the identity. With $\mathbf{C}$ proportional to $\mathbf{H}^{-1}$ from the start, a run on the ellipsoid would be a run on the sphere from the transformed starting point, by the linear invariance above. On Rosenbrock's function, $\sum_{i=1}^{n-1} 100(x_i^2 - x_{i+1})^2 + (1 - x_i)^2$, one run (seed 16) converged to the function's other local minimum, near $(-1, 1, \dots, 1)$ with $f = 3.99$. Step-size control prevents premature convergence, but not convergence to a local optimum (Hansen, 2016, §5).

### What each update contributes

To measure what each piece contributes, the script `cmaes_components.py` reruns the same 30 starts with parts of the algorithm switched off:

- the rank-one update ($c_1 = 0$);
- the rank-μ update ($c_\mu = 0$);
- the cumulation of $\mathbf{p}_c$ ($c_c = 1$, so the rank-one update sees only the current step and loses its sign);
- both covariance updates, which leaves a $(\mu/\mu_W, \lambda)$-ES with cumulative step-size adaptation and $\mathbf{C} = \mathbf{I}$.

**Example (which update matters at which population size).** On the ellipsoid, the rank-one update matters more with the default $\lambda = 10$ and the rank-μ update with $\lambda = 50$, as Hansen's division of labor above predicts. The table bears that out.

Evaluations to $f \le 10^{-8}$ in ten dimensions, median [IQR]; all 30 runs reached the target in every cell except the last row:

| Variant | Sphere, $\lambda = 10$ | Ellipsoid, $\lambda = 10$ | Sphere, $\lambda = 50$ | Ellipsoid, $\lambda = 50$ |
|---|---|---|---|---|
| Full | 1,344 [1,314, 1,379] | 5,628 [5,469, 5,694] | 3,958 [3,880, 4,095] | 8,460 [8,260, 8,719] |
| Rank-μ only | 1,375 [1,353, 1,436] | 10,254 [9,879, 10,587] | 4,094 [3,908, 4,164] | 9,346 [9,087, 9,648] |
| Rank-one only | 1,351 [1,326, 1,402] | 7,999 [7,809, 8,118] | 5,095 [4,972, 5,200] | 28,674 [28,295, 29,148] |
| No cumulation of $\mathbf{p}_c$ | | 7,769 [7,141, 8,230] | | 8,837 [8,594, 9,001] |
| No covariance adaptation | 1,422 [1,388, 1,512] | 0/30 within $10^5$ | 5,309 [5,152, 5,425] | 0/30 within $2 \times 10^5$ |

The ellipsoid columns show the division of labor that Hansen (2016, §3.4) describes.

- **$\lambda = 10$.** The rank-one update matters more. Removing it nearly doubles the cost (10,254 against 5,628), while removing the rank-μ update costs 42%.
- **$\lambda = 50$.** The roles reverse. The rank-μ update alone is within 11% of the full algorithm, and the rank-one update alone needs more than three times as many evaluations. A large population carries much more information per generation than a single path vector can hold.
- **Cumulation** is worth 38% at $\lambda = 10$ and about 4% at $\lambda = 50$, again because it matters most when each generation says little.

Without covariance adaptation no run solved the ellipsoid, the case of the [[one-fifth-success-rule|1/5 rule]] and of single step sizes in [[mu-lambda-selection-and-self-adaptation|self-adaptation]]. On the sphere, where the identity is already the right shape, every variant at $\lambda = 10$ is within 6% of the full algorithm. At $\lambda = 50$ the two variants without the rank-μ update were about 30% slower. Our reading, not tested further here, is that the rank-μ update with a large population also rescales $\mathbf{C}$ as a whole and so assists the step-size control. With $\lambda = 50$ in ten dimensions, that control keeps $\sigma$ larger than optimal (compare the experiment on cumulative step-size adaptation in [[mu-lambda-selection-and-self-adaptation|self-adaptation]]).

As a check against the reference behavior, the script's `--reference` option reruns the same starts with pycma 4.5.0, Hansen's Python package. Its `purecma` module also uses positive weights only. It differs from the table in three details: a slightly different damping, a $c_\mu$ without the $1/4$ term (0.0202 instead of 0.0236 for $n = 10$), and a squared-norm form of the step-size rule. It needs medians of 1,475, 5,910 and 6,310 evaluations on the sphere, ellipsoid and Rosenbrock, with 29 of 30 Rosenbrock runs succeeding. The full `cma.CMAEvolutionStrategy`, with negative weights, needs 1,405, 4,005 and 5,275, with 28 of 30. Both count whole generations, which adds about half a generation (5 evaluations) to their medians compared with the per-evaluation count used here. On the sphere and Rosenbrock, the medians here are within 10% of purecma's and within 14% of the full package's. On the ellipsoid, the full package, whose defaults include active covariance adaptation, needs about 30% fewer evaluations than either positive-weight version.

## Restarts with increasing population size

The Rosenbrock run that ended in a local minimum shows what a local method faces on a function with many of them. Larger populations and restarts are the remedy. The default population is small, which makes CMA-ES fast and local. Rastrigin's function, $10n + \sum_{i=1}^n (x_i^2 - 10\cos 2\pi x_i)$, has many regular local minima. On such functions a larger population samples more of the search space in each generation, and Hansen and Kern (2004) found that increasing $\lambda$ improved performance on six of the eight multimodal test functions they studied.

Auger and Hansen (2005) turned this into a restart strategy, **IPOP-CMA-ES**. Whenever a run meets one of a set of stopping criteria, a new, independent run starts from a fresh uniform point with the population size doubled. The criteria detect stagnation and numerical trouble:

- the best values of the last $10 + \lceil 30n/\lambda \rceil$ generations no longer differ;
- the step size has fallen below a tolerance in every coordinate;
- adding a tenth of a standard deviation along a principal axis, or a fifth along a coordinate, no longer changes the mean;
- the condition number of $\mathbf{C}$ exceeds $10^{14}$.

On the 25 functions of the CEC 2005 benchmark, they compared IPOP with restarts at a constant small population. The two performed similarly on unimodal functions. On multimodal functions IPOP was significantly better in 29 of 60 cases and significantly worse in 4.

The script reproduces the idea on Rastrigin's function in 10 dimensions. It starts from $[-5.12, 5.12]^{10}$ with $\sigma_0 = 5.12$, uses the CEC 2005 budget of $10^4 n = 10^5$ evaluations, and applies a subset of Auger and Hansen's stopping criteria. A single run with the default $\lambda = 10$ never reaches $f \le 10^{-8}$. None of the 30 runs does, and their best values have a median of 11.9, the mark of a local minimum. With IPOP restarts, 28 of 30 runs reach the global minimum, after a median of 83,464 evaluations [IQR 51,101 to 87,386]. The successful runs found it with $\lambda = 80$ in one case, $\lambda = 160$ in 12, and $\lambda = 320$ in 15.

A later variant, **BIPOP-CMA-ES** (Hansen, 2009), splits the budget between two interlaced restart regimes, one with increasing population sizes as in IPOP and one with varying small populations.

## Standing in black-box benchmarking

How does CMA-ES compare with other optimizers, not only with its own variants? The BBOB workshop at GECCO 2009 benchmarked 31 algorithms on 24 noiseless functions in up to 40 dimensions, with runtime measured in function evaluations. The benchmark's organizers, Hansen, Auger, Ros, Finck, and Pošík (2010), among them the designer of CMA-ES, report that the best choice depends strongly on the budget. For budgets below $500n$ evaluations, the best performers were NEWUOA, MCS, and GLOBAL. For larger budgets, BIPOP-CMA-ES and IPOP-SEP-CMA-ES became superior. In two dimensions, a Nelder-Mead variant was clearly best overall. Wierstra et al. (2014) later used the same benchmark for xNES and took BIPOP-CMA-ES, which they call the winner of the 2009 edition, as the reference point. In the direct comparison they report, xNES with adaptation sampling was significantly better on 6 functions and significantly worse on 18.

The fair summary is that restart variants of CMA-ES are among the strongest general-purpose methods for continuous black-box optimization when the budget is moderate to large. That holds in the low to moderate dimensions those benchmarks cover. They are not the best choice everywhere. In the same benchmark, small budgets favored NEWUOA, MCS and GLOBAL, and two-dimensional problems a Nelder-Mead variant. At budgets of a hundred or so evaluations the usual alternative is Bayesian optimization: [[evolved-designs-in-engineering|Evolved designs in engineering]] reports a NeurIPS 2020 challenge, 16 batches of 8 evaluations, in which pycma scored little better than random search against Bayesian-optimization baselines. The [[no-free-lunch-theorems|no free lunch theorems]] rule out a universal winner over all problems.

## Against the binary GA of the course assignment

Earlier in the course, the same kind of problem met a very different algorithm. The course's second assignment ran a binary [[simple-genetic-algorithm|genetic algorithm]] on De Jong's test functions, including Rosenbrock's function in two dimensions on $[-2.048, 2.048]^2$. It used a population of 20 for 50 generations: 1,000 evaluations. [[de-jong-test-functions-ga|The article on that assignment]] reran the GA over 30 seeds. Its best value had a median of 0.053 [IQR 0.013 to 0.207] with 8 bits per variable and 0.125 [0.031 to 0.351] with 16 bits. The 8-bit grid cannot represent any point better than 0.0016.

The script gives CMA-ES the same function, box and budget: $n = 2$, so $\lambda = 6$, $\mathbf{m}_0$ uniform in the box, $\sigma_0 = 0.3 \times 4.096$, and 166 generations, 996 evaluations. Over 30 seeds the best value has a median of $7.0 \times 10^{-24}$ [IQR $3.1 \times 10^{-27}$ to $9.2 \times 10^{-21}$]. Of the 30 runs, 29 reach $10^{-8}$, after a median of 525 evaluations, and the last ends at $5.8 \times 10^{-8}$. Every run's best point lies inside the box, although the script imposes no bounds.

The gap is large, but the comparison is not a contest between equals, and it should be read with its differences stated:

- **Representation.** The GA searches a grid of bit strings decoded into the box, with Hamming cliffs between some neighboring values (see [[binary-encoding-and-gray-codes|binary encoding and Gray codes]]). CMA-ES samples real vectors at floating-point precision.
- **Operators.** The assignment fixed the GA's operators: fitness-proportionate selection on $1/(f+1)$, which loses pressure as values approach zero; two-point crossover; bit-flip mutation at a fixed rate; and no elitism. CMA-ES adapts its step size and shape every generation.
- **Dimension.** Two variables is a small problem. The 10-dimensional results above are a different experiment, and in 2-D the BBOB comparison found a Nelder-Mead variant best overall.

What the comparison shows is the value of two things for a continuous problem: a representation and variation operator that match it, and a mutation distribution that adapts as the search proceeds. It does not show that one family of evolutionary algorithms is better than the other. A real-coded GA with operators such as those in [[crossover-and-mutation-operators|crossover and mutation operators]] could narrow the gap; this article does not test that.

## Limitations

- **Cost per evaluation.** Storing $\mathbf{C}$ takes $O(n^2)$ memory, and the eigendecomposition $O(n^3)$ time. Postponing the decomposition for about $1/(10n(c_1 + c_\mu))$ generations reduces the internal effort to $O(n^2)$ per sampled point (Hansen, 2016, App. B.2). Separable variants adapt only the diagonal. They trade the ability to learn rotations for linear cost; the [[natural-evolution-strategies|separable natural evolution strategy]] is one.
- **Noise.** Path-length control can fail to find good step sizes on very noisy functions (Hansen, 2016, §4).
- **Local optima.** A single run is a local search with a large, adaptive neighborhood. Restarts, larger populations, or problem knowledge are needed on rugged [[fitness-landscapes|fitness landscapes]], as the Rosenbrock failure and the Rastrigin runs above show.

## What we have learned

CMA-ES learns the shape of a problem from rankings alone. Weighted recombination moves the mean, and $\mu_{\text{eff}}$ measures how much averaging that buys. Cumulative step-size adaptation, with the steps first stripped of the distribution's shape, sets the scale. The rank-μ and rank-one updates set the shape, the first from the whole population and the second from the path of the mean. On the topic's ellipsoid the learned matrix approached the inverse Hessian to within a condition number of about three, and rotating the ellipsoid changed nothing. Learning that shape is where most of the 5,628 evaluations go.

The design is a set of rules, each with its own argument. Is there one principle from which they follow? For part of the design, approximately. Without its evolution paths, CMA-ES's updates of the mean and covariance approximately follow the natural gradient of expected fitness with respect to the parameters of the search distribution (Akimoto, Nagata, Ono, and Kobayashi, 2010). The natural gradient is the gradient multiplied by the inverse of the Fisher information matrix, which [[fisher-information-and-the-cramer-rao-bound|Fisher Information and the Cramér–Rao Bound]] defines. [[natural-evolution-strategies|Natural evolution strategies]] start from that principle, and follow it to the simple evolution strategies used to train neural networks.

## References

- Akimoto, Y., Nagata, Y., Ono, I., and Kobayashi, S. (2010). Bidirectional relation between CMA evolution strategies and natural evolution strategies. In *Parallel Problem Solving from Nature, PPSN XI*, Lecture Notes in Computer Science 6238, 154–163. Springer.
- Auger, A., and Hansen, N. (2005). A restart CMA evolution strategy with increasing population size. In *Proceedings of the 2005 IEEE Congress on Evolutionary Computation*, vol. 2, 1769–1776.
- Hansen, N. (2009). Benchmarking a BI-population CMA-ES on the BBOB-2009 function testbed. In *Proceedings of the 11th Annual Conference Companion on Genetic and Evolutionary Computation (GECCO 2009)*, 2389–2396.
- Hansen, N. (2016). The CMA evolution strategy: A tutorial. arXiv:1604.00772 (version 2, 2023).
- Hansen, N., Auger, A., Ros, R., Finck, S., and Pošík, P. (2010). Comparing results of 31 algorithms from the black-box optimization benchmarking BBOB-2009. In *Proceedings of the 12th Annual Conference Companion on Genetic and Evolutionary Computation (GECCO 2010)*, 1689–1696.
- Hansen, N., and Kern, S. (2004). Evaluating the CMA evolution strategy on multimodal test functions. In *Parallel Problem Solving from Nature, PPSN VIII*, Lecture Notes in Computer Science 3242, 282–291. Springer.
- Hansen, N., Müller, S. D., and Koumoutsakos, P. (2003). Reducing the time complexity of the derandomized evolution strategy with covariance matrix adaptation (CMA-ES). *Evolutionary Computation*, 11(1), 1–18.
- Hansen, N., and Ostermeier, A. (1996). Adapting arbitrary normal mutation distributions in evolution strategies: the covariance matrix adaptation. In *Proceedings of the 1996 IEEE International Conference on Evolutionary Computation*, 312–317.
- Hansen, N., and Ostermeier, A. (2001). Completely derandomized self-adaptation in evolution strategies. *Evolutionary Computation*, 9(2), 159–195.
- Jastrebski, G. A., and Arnold, D. V. (2006). Improving evolution strategies through active covariance matrix adaptation. In *Proceedings of the 2006 IEEE International Conference on Evolutionary Computation*, 2814–2821.
- Wierstra, D., Schaul, T., Glasmachers, T., Sun, Y., Peters, J., and Schmidhuber, J. (2014). Natural evolution strategies. *Journal of Machine Learning Research*, 15, 949–980.
