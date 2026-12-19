---
title: Quality Indicators for Pareto Fronts
summary: How the output of a multi-objective optimizer is reduced to a number. Hypervolume, generational distance, IGD and IGD+, spacing, the spread Δ, and the ε-indicator, computed on constructed fronts; where they disagree, how the hypervolume ranking flips with the reference point, what exact hypervolume computation costs, and what Zitzler and colleagues proved unary indicators can and cannot say.
tags: evolutionary computation, multi-objective optimization, performance indicators, hypervolume, benchmarking
parent: multi-objective-optimization
---

The hypervolume, the region a set of objective vectors dominates up to a reference point, is Pareto compliant. If one set is better than another and its points strictly dominate the reference point, its hypervolume is larger. Its ranking of incomparable sets can flip with the reference point, here at $r = 59/48 \approx 1.229$, and exact computation is #P-hard. Generational distance measures closeness only, and IGD closeness and coverage. Each can rank a dominated set first, which IGD+ repairs. On four constructed six-point fronts every indicator puts the even front first, but they disagree below it. Zitzler et al. (2003) proved that no finite combination of unary indicators can always show that one set is better than another; binary indicators such as the ε-indicator can.

[[nsga-ii|NSGA-II]]'s 30 runs on ZDT1 were each reduced to a few numbers: a median hypervolume of 0.86918, a generational distance of 0.00124 and an IGD of 0.00511. Each number summarizes a set of 100 points. What does each one measure, and when two optimizers return different fronts, can such numbers say which front is better? Each measures a different mixture of closeness to the front, coverage of it and evenness along it. A number can show that one front is not worse than another. No finite set of such numbers can always show that it is better.

A **quality indicator** maps a set of objective vectors to a single number. A good approximation of a front is usually expected to be close to it, to cover its whole extent, and to spread its points over it rather than bunching them. No list of such criteria defines quality exactly (Zitzler, Thiele, Laumanns, Fonseca, and Grunert da Fonseca, 2003), and different indicators weigh these properties differently. This article is the unit's home for the hypervolume, generational distance and IGD. [[nsga-ii|NSGA-II]], [[multi-objective-evolutionary-algorithms|multi-objective evolutionary algorithms]] and [[pareto-optimal-ranking-of-optimizers|the Pareto-optimal ranking of optimizers]] use them as defined here.

The difficulty shows up with two optimizers on a problem with two objectives, both to be minimized, whose true front is the line $f_1 + f_2 = 1$ for $0 \le f_1 \le 1$. The first returns six points that lie exactly on the front, but all between $f_1 = 0.4$ and $f_1 = 0.6$. The second returns six points spread evenly from one end of the front to the other, but each sits $0.1$ behind it in both objectives. Which result is better? Neither set dominates the other: each contains points that no point of the other set beats. Under [[pareto-dominance|Pareto dominance]] the two are simply incomparable, and yet papers comparing [[multi-objective-evolutionary-algorithms|multi-objective evolutionary algorithms]] must rank them. On this example, the indicators below split almost evenly.

Here is the route. First we fix the notation and four constructed fronts. Then we define the hypervolume, see how its reference point can reverse a ranking, and what it costs to compute. Next come the distance indicators GD, IGD and IGD+, followed by spacing, spread and the ε-indicator. Finally we set all of them side by side on the four fronts, and state what Zitzler and colleagues proved about what any such number can show. The article assumes [[pareto-dominance|Pareto dominance]].

## Setting and notation

All objectives are minimized. An optimizer's output is an **approximation set** $A = \{\mathbf{a}_1, \dots, \mathbf{a}_n\}$ of mutually non-dominated objective vectors in $m$ dimensions. Several indicators also need a **reference set** $Z = \{\mathbf{z}_1, \dots, \mathbf{z}_k\}$, a dense, evenly spaced sample of the true front. It is known for benchmark problems and unknown for most real ones. The hypervolume needs instead a single **reference point** $\mathbf{r}$, worse than every point of interest in every objective.

Why not use ZDT1, where the unit's runs were measured? On a ZDT run, closeness, coverage and evenness all change at once. Constructed fronts on a straight-line front can change one property at a time. The examples use four of them, each with six points on or near the line $f_1 + f_2 = 1$:

- **A, even:** $f_1 = 0, 0.2, 0.4, 0.6, 0.8, 1$, on the front.
- **B, clustered:** $f_1 = 0.40, 0.44, \dots, 0.60$, on the front but covering a fifth of it.
- **C, shifted:** the points of A moved by $+0.1$ in both objectives, so every point of C is dominated by a point of A.
- **D, uneven:** $f_1 = 0, 0.05, 0.1, 0.15, 0.2, 1$, on the front, with both ends covered but a large gap.

B and C are the two optimizers of the opening. The reference set $Z$ is 101 evenly spaced points on the front, and the hypervolume reference point is $(1.1, 1.1)$.

## Hypervolume

The **hypervolume** of $A$ is the size of the region of objective space that $A$ dominates, bounded by the reference point:

$$\mathrm{HV}(A) = \lambda\Big( \bigcup_{\mathbf{a} \in A} [a_1, r_1] \times [a_2, r_2] \times \dots \times [a_m, r_m] \Big),$$

where $\lambda$ is Lebesgue measure: area for two objectives, volume for three. Larger is better. Zitzler and Thiele (1998) introduced it as a measure of the size of the space that a set of solutions covers. They used it again to compare algorithms when they proposed the strength Pareto evolutionary algorithm (Zitzler and Thiele, 1999).

Each point contributes a box reaching to the reference point, and the hypervolume is the area of the union of the boxes. In two dimensions the union is a staircase. For the even front A, sorting the points by $f_1$ and adding horizontal strips gives

$$\mathrm{HV}(A) = 1.1 \times 0.1 + (0.9 + 0.7 + 0.5 + 0.3 + 0.1) \times 0.2 = 0.610.$$

The sweep behind that sum is simple enough to do by hand:

1. Sort the points by $f_1$.
2. Keep a running value, the lowest $f_2$ seen so far, starting at the reference point's $r_2$.
3. Each point adds a horizontal strip. Its width runs from the point to the reference point, $r_1 - f_1$, and its height is the drop from the running value to the point's own $f_2$.

A point whose $f_2$ is not below the running value is dominated and adds nothing. For A, the script `tools/experiments/evolution/indicators_worked.py` gives:

| Point | Width $r_1 - f_1$ | Height | Strip area | Exclusive contribution |
|---|---|---|---|---|
| (0.0, 1.0) | 1.1 | 0.1 | 0.110 | 0.020 |
| (0.2, 0.8) | 0.9 | 0.2 | 0.180 | 0.040 |
| (0.4, 0.6) | 0.7 | 0.2 | 0.140 | 0.040 |
| (0.6, 0.4) | 0.5 | 0.2 | 0.100 | 0.040 |
| (0.8, 0.2) | 0.3 | 0.2 | 0.060 | 0.040 |
| (1.0, 0.0) | 0.1 | 0.2 | 0.020 | 0.020 |
| Total | | | 0.610 | 0.200 |

The strips are not the points' own contributions. The first strip, for example, also contains area that $(0.2, 0.8)$ dominates. The last column answers a different question: how much hypervolume would be lost if that one point were removed? In two dimensions this **exclusive contribution** is the rectangle between a point and its two neighbors, $(f_1^{\text{next}} - f_1) \times (f_2^{\text{prev}} - f_2)$. The part of the point's box to the right of the next point's $f_1$ is also dominated by the next point, which has a lower $f_2$. The part above the previous point's $f_2$ is also dominated by the previous point, which has a lower $f_1$. What remains is the rectangle, and no other point of the set reaches into it. The reference point stands in for a missing neighbor at either end. An interior point of A owns a $0.2 \times 0.2$ square; an end point owns only $0.2 \times 0.1$, because the reference point is 0.1 beyond it. The exclusive contributions add up to 0.200, much less than the total, since most of the region is dominated by several points at once. Algorithms that select on the hypervolume, such as SMS-EMOA in [[multi-objective-evolutionary-algorithms|multi-objective evolutionary algorithms]], discard the point with the smallest exclusive contribution from the worst-ranked front.

{{figure: hypervolume-strips.svg | The hypervolume of front A drawn as six horizontal strips, alternately shaded, with each strip's width × height = area written beside it; the areas add up to 0.61. The dashed outline is the box of one point, (0.4, 0.6), which reaches to the reference point (1.1, 1.1). Notice that this box spans several strips, which is why a strip is not a point's own contribution. The union of all six boxes is the staircase-shaped shaded region.}}

**Example (a dominated point adds nothing).** Adding a seventh point, $(0.5, 0.6)$, to A does not change the hypervolume at all. The point $(0.4, 0.6)$ dominates it, so its box lies inside the box of $(0.4, 0.6)$ and adds no new area. A dominated point never changes the hypervolume.

### Why the hypervolume is trusted

The hypervolume is popular because it respects dominance. Zitzler et al. (2003) call one approximation set **better** than another if every point of the second is weakly dominated by some point of the first and the reverse does not hold. They observed that if $A$ is better than $B$, then $\mathrm{HV}(A) > \mathrm{HV}(B)$. The proof below shows that this holds provided every point of $A$ strictly dominates the reference point. An indicator with this property is called **Pareto compliant**, and the hypervolume is the only widely used unary indicator known to have it (Ishibuchi, Masuda, Tanigaki, and Nojima, 2015).

The idea: $A$ dominates everything $B$ dominates, and it contains a point that $B$ does not weakly dominate, next to which a small box is dominated by $A$ and by nothing in $B$.

*Proof.* Every point of $B$ is weakly dominated by some point of $A$, so the box of each point of $B$ lies inside the box of a point of $A$. The region dominated by $B$ is therefore part of the region dominated by $A$, and $\mathrm{HV}(A) \ge \mathrm{HV}(B)$.

For the strict inequality, the reverse relation fails, so some point $\mathbf{a}$ of $A$ is not weakly dominated by any point of $B$. For each $\mathbf{b} \in B$ there is then an objective $i(\mathbf{b})$ with $b_{i(\mathbf{b})} > a_{i(\mathbf{b})}$. Let $\delta$ be the smallest of the finitely many positive numbers $b_{i(\mathbf{b})} - a_{i(\mathbf{b})}$, over $\mathbf{b} \in B$, and $r_i - a_i$, over the objectives $i$. Consider the small box of points $\mathbf{y}$ with $a_i \le y_i < a_i + \delta$ for every $i$. Each such $\mathbf{y}$ lies in the box of $\mathbf{a}$, since $a_i \le y_i < r_i$. It lies in the box of no $\mathbf{b} \in B$, since $y_{i(\mathbf{b})} < a_{i(\mathbf{b})} + \delta \le b_{i(\mathbf{b})}$. So the region dominated by $A$ contains the region dominated by $B$ and, in addition, a box of volume $\delta^m > 0$. Hence $\mathrm{HV}(A) \ge \mathrm{HV}(B) + \delta^m > \mathrm{HV}(B)$. $\blacksquare$

**Example (a larger hypervolume does not mean better).** The hypervolume of B is 0.466 and that of C is 0.400, but B is not better than C. The guarantee runs in one direction only. $\mathrm{HV}(B) > \mathrm{HV}(C)$ shows that C is not better than B, but the two may still be incomparable, and B and C are. No point of C weakly dominates B's point $(0.4, 0.6)$: the coordinates of every point of C sum to 1.2, more than $0.4 + 0.6 = 1$. No point of B weakly dominates C's point $(0.1, 1.1)$: every point of B has $f_1 \ge 0.4$. The guarantee also assumes that the points lie inside the box bounded by $\mathbf{r}$. A point that does not strictly dominate the reference point contributes nothing, however good it is in the other objectives.

### The reference point changes the ranking

That last caveat has practical consequences. Take two sets of four points, both on the true front:

- **P** includes both ends: $f_1 = 0, \tfrac{1}{3}, \tfrac{2}{3}, 1$.
- **Q** keeps away from the ends: $f_1 = 0.125, 0.375, 0.625, 0.875$.

No point of either set dominates a point of the other, since all eight points are distinct points of the line $f_1 + f_2 = 1$. Put the reference point at $(r, r)$ with $r \ge 1$ and sum the strips. P's points are $(0, 1)$, $(\tfrac{1}{3}, \tfrac{2}{3})$, $(\tfrac{2}{3}, \tfrac{1}{3})$ and $(1, 0)$. The first strip has width $r$ and height $r - 1$, and the other three have height $\tfrac{1}{3}$:

$$\mathrm{HV}(P) = r(r - 1) + \tfrac{1}{3}\big[(r - \tfrac{1}{3}) + (r - \tfrac{2}{3}) + (r - 1)\big] = r^2 - r + r - \tfrac{2}{3} = r^2 - \tfrac{2}{3}.$$

Q's points are $(0.125, 0.875)$, $(0.375, 0.625)$, $(0.625, 0.375)$ and $(0.875, 0.125)$. The first strip has width $r - \tfrac{1}{8}$ and height $r - \tfrac{7}{8}$, and the other three have height $\tfrac{1}{4}$:

$$\mathrm{HV}(Q) = (r - \tfrac{1}{8})(r - \tfrac{7}{8}) + \tfrac{1}{4}\big[(r - \tfrac{3}{8}) + (r - \tfrac{5}{8}) + (r - \tfrac{7}{8})\big] = r^2 - r + \tfrac{7}{64} + \tfrac{3r}{4} - \tfrac{30}{64} = r^2 - \tfrac{r}{4} - \tfrac{23}{64}.$$

Subtracting, with $\tfrac{2}{3} - \tfrac{23}{64} = \tfrac{128 - 69}{192} = \tfrac{59}{192}$,

$$\mathrm{HV}(P) - \mathrm{HV}(Q) = \frac{r}{4} - \frac{59}{192},$$

which changes sign at $r = 4 \times \tfrac{59}{192} = 59/48 \approx 1.229$.

**Example (the reference point at the nadir).** At $r = 1.0$, the nadir point, Q has the larger hypervolume. The end points of P lie on the boundary of the box and add nothing, while all four of Q's points are in the interior. As the reference point moves away, the boxes of P's end points grow with it, and P overtakes Q:

| Reference point | HV(P) | HV(Q) | Larger |
|---|---|---|---|
| (1.0, 1.0) | 0.3333 | 0.3906 | Q |
| (1.1, 1.1) | 0.5433 | 0.5756 | Q |
| (1.2, 1.2) | 0.7733 | 0.7806 | Q |
| (1.3, 1.3) | 1.0233 | 1.0056 | P |
| (1.5, 1.5) | 1.5833 | 1.5156 | P |
| (2.0, 2.0) | 3.3333 | 3.1406 | P |

The strip sums show the mechanism. At $r = 1.0$, only P's two interior points count: $\tfrac{2}{3} \times \tfrac{1}{3} + \tfrac{1}{3} \times \tfrac{1}{3} = 0.3333$. At $r = 1.3$, all four count: $1.3 \times 0.3 + 0.9667 \times \tfrac{1}{3} + 0.6333 \times \tfrac{1}{3} + 0.3 \times \tfrac{1}{3} = 1.0233$. Each end point of P now owns a $0.3 \times \tfrac{1}{3}$ rectangle, 0.1 of area, that no other point covers.

In general, moving the reference point out adds a band along the top of the box and a band along its right side. The top band starts at the set's smallest $f_1$, and the right band at its smallest $f_2$. P reaches $f_1 = 0$ and $f_2 = 0$, so its bands run the full width of the box; Q's start 0.125 in from each axis. From $r = 1.0$ to $r = 1.3$, P gains $1.0233 - 0.3333 = 0.69$ and Q gains $1.0056 - 0.3906 = 0.615$. The difference is the two missing pieces, $2 \times 0.125 \times 0.3 = 0.075$. That is why the gap between the two hypervolumes grows linearly in $r$, with slope $2 \times 0.125 = \tfrac{1}{4}$, as the formula above says.

{{figure: reference-point.svg | Top: the regions dominated by P and Q, darker for the reference point (1.0, 1.0) and lighter for the extra area added at (1.3, 1.3). At r = 1.0, P's end points sit on the edge of the box and own nothing; at r = 1.3 each owns a strip along the top or right edge. Bottom: HV(P) − HV(Q) as the reference point moves from (1, 1) to (2, 2). Notice that it is a straight line crossing zero at r = 59/48 ≈ 1.229, so the ranking of the two sets depends on which side of that value the reference point is placed.}}

Neither choice is wrong; they encode different preferences about the ends of the front. A reference point slightly worse than the nadir point is the usual convention. Ishibuchi, Imada, Setoguchi, and Nojima (2018) show that it is not always appropriate for fair comparison, and propose a principled way to choose it. A comparison that reports hypervolumes without the reference point, and without the normalization applied to the objectives, cannot be reproduced. Normalization matters because the hypervolume multiplies quantities measured in each objective's units. An objective with a large range dominates the volume. A reference point set a fixed distance beyond the nadir also sits at a different relative position in each objective. So objectives are usually normalized first.

### Computational cost

In two dimensions the staircase needs only a sort, so the hypervolume costs $O(n \log n)$. In general it is hard. Computing the volume of a union of axis-parallel boxes that share a common corner, which is exactly the hypervolume, is #P-hard (Bringmann and Friedrich, 2010). So no exact algorithm can run in time polynomial in both the number of points and the number of objectives unless P = NP. Exact algorithms therefore trade on structure:

- The WFG algorithm adds the points one at a time and computes the volume each new point contributes exclusively, by bounding the earlier points against it (While, Bradstreet, and Barone, 2012).
- The box decomposition algorithm HBDA partitions the dominated region into boxes and runs in $O(n^{\lfloor (m-1)/2 \rfloor + 1})$ time for $m$ objectives (Lacour, Klamroth, and Fonseca, 2017).

Lacour and colleagues cite WFG as one of the two most efficient exact algorithms in practice above four objectives. They also showed that, for $m \ge 4$, WFG's worst case lies between $\Omega(n^{\lfloor m/2 \rfloor} \log n)$ and $O(n^{m-1})$. With many objectives, studies often fall back on Monte Carlo estimates of the hypervolume. Bringmann and Friedrich (2010) also gave a randomized approximation scheme that runs in polynomial time.

The hypervolume folds closeness and coverage into one area. The next indicators measure distance to the front directly.

## Generational distance

**Generational distance** (GD) measures convergence alone: how far the approximation set lies from the front. Van Veldhuizen (1999) defined it as

$$\mathrm{GD}(A) = \frac{1}{n} \Big( \sum_{i=1}^{n} d_i^{\,p} \Big)^{1/p}, \qquad d_i = \min_{\mathbf{z} \in Z} \lVert \mathbf{a}_i - \mathbf{z} \rVert,$$

where $d_i$ is the Euclidean distance from $\mathbf{a}_i$ to the nearest reference point. The form usually quoted uses $p = 2$. Then the value depends on the number of points as well as their distances: six points each $0.141$ from the front give $0.141 / \sqrt{6} = 0.058$. Many later studies use $p = 1$, the plain mean of the $d_i$, which Ishibuchi et al. (2015) adopt because its meaning is clear. This article, like the rest of the unit, uses $p = 1$. Smaller is better, and zero means every point lies on the front.

For front C, each point is the point of A moved by $(0.1, 0.1)$, straight away from the line $f_1 + f_2 = 1$. Its nearest reference point is the point of A it came from, at distance $0.1\sqrt{2} = 0.141$. All six distances are equal, and $\mathrm{GD}(C) = 0.141$.

**Example (GD cannot see coverage).** The GD of front B, which covers only a fifth of the front, is zero, as for A and D. Each of B's points lies on the front and coincides with one of the 101 reference points, and GD does not look at coverage. A GD of zero does not mean a good result, only a converged one.

Worse, GD can prefer a dominated set. Zitzler et al. (2003) gave the example of a front consisting of the two points $(1, 0)$ and $(0, 10)$, with approximation sets $A' = \{(2, 5)\}$ and $B' = \{(3, 9)\}$. The point $(2, 5)$ dominates $(3, 9)$. Yet $(3, 9)$ is closer to $(0, 10)$ than $(2, 5)$ is to either reference point. The distance from $(3, 9)$ to $(0, 10)$ is $\sqrt{3^2 + 1^2} = 3.162$. The distances from $(2, 5)$ are $\sqrt{1^2 + 5^2} = 5.099$ to $(1, 0)$ and $\sqrt{2^2 + 5^2} = 5.385$ to $(0, 10)$. So $\mathrm{GD}(A') = 5.099$ and $\mathrm{GD}(B') = 3.162$, and GD ranks the dominated set first.

GD measures from the set to the front. The next indicator measures the other way.

## Inverted generational distance and IGD+

**Inverted generational distance** (IGD) reverses the direction of measurement. It is the average distance from each reference point to the nearest point of $A$:

$$\mathrm{IGD}(A) = \frac{1}{k} \sum_{j=1}^{k} \min_{\mathbf{a} \in A} \lVert \mathbf{z}_j - \mathbf{a} \rVert.$$

Ishibuchi et al. (2015) trace the name to Coello Coello and Reyes Sierra (2004), and note that similar measures had been used earlier. Every part of the front must find a nearby point, so IGD penalizes gaps as well as distance. It is small only if the set both converges and covers the front.

**Example (the worst IGD of the four fronts).** B has the worst IGD of the four fronts, 0.232, although all its points lie on the front. Reference points near either end of the front are far from its cluster. Split by where the reference point lies:

- the 40 reference points with $f_1 < 0.4$ contribute distances summing to 11.597, the largest being $0.4\sqrt{2} = 0.566$, from the end $(0, 1)$ to the cluster's first point $(0.4, 0.6)$;
- the 40 with $f_1 > 0.6$ contribute the same, by symmetry;
- the 21 inside the cluster contribute only 0.283 in total.

The mean is $23.476 / 101 = 0.232$. Almost all of B's IGD comes from the parts of the front it does not cover. Ishibuchi et al. (2015) describe IGD as the indicator most frequently used in studies with many objectives, where the hypervolume is expensive. It inherits a dependence on $Z$. The indicator rewards approximating the reference set, so a sparse or unevenly sampled $Z$ distorts it.

{{figure: gd-and-igd.svg | Left: GD measures from the approximation set to the reference front. Each point of the shifted front C has a segment of length 0.141 to its nearest reference point. Right: IGD measures the other way. For each reference point along the front, the curve gives its distance to the nearest point of A, B or C; the dotted lines are the means, which are the IGD values. Notice that B's curve is near zero over its cluster but climbs to 0.566 at both ends, so B has the highest IGD even though all its points lie on the front.}}

IGD is not Pareto compliant either. Add $D' = \{(2, 1)\}$ to the example of the previous section. $D'$ dominates $A'$, but $\mathrm{IGD}(A') = (5.099 + 5.385)/2 = 5.242$ and $\mathrm{IGD}(D') = 5.317$, because $(2, 1)$ is far from the reference point $(0, 10)$ (Ishibuchi et al., 2015). The remedy proposed by Ishibuchi et al. (2015), **IGD+**, changes the distance. Only the amounts by which a point is worse than the reference point count:

$$d^{+}(\mathbf{z}, \mathbf{a}) = \sqrt{\textstyle\sum_{i=1}^{m} \big(\max\{a_i - z_i, 0\}\big)^2 }.$$

A point that is better than $\mathbf{z}$ in some objective is not penalized for it. With this distance, $\mathrm{IGD^{+}}(D') = 1.707$, $\mathrm{IGD^{+}}(A') = 3.550$, and $\mathrm{IGD^{+}}(B') = 6.110$, in the order dominance requires.

The calculation for $D' = (2, 1)$ shows where the difference comes from. From the reference point $(0, 10)$, the Euclidean distance is $\sqrt{2^2 + 9^2} = 9.220$. But $D'$ is 9 better than $(0, 10)$ in $f_2$, and only its excess of 2 in $f_1$ counts under $d^{+}$, so $d^{+} = \sqrt{2^2 + 0^2} = 2$. From $(1, 0)$, $D'$ is worse in both objectives, by 1 each, and both distances are $\sqrt{2} = 1.414$. IGD averages $9.220$ and $1.414$ to get $5.317$; IGD+ averages $2$ and $1.414$ to get $1.707$.

The other two values come out the same way. $A' = (2, 5)$ is worse than $(1, 0)$ by 1 and 5, so $d^{+} = \sqrt{26} = 5.099$. It is worse than $(0, 10)$ only in $f_1$, by 2, so $d^{+} = 2$, and $\mathrm{IGD^{+}}(A') = (5.099 + 2)/2 = 3.550$. $B' = (3, 9)$ is worse than $(1, 0)$ by 2 and 9, so $d^{+} = \sqrt{85} = 9.220$. It is worse than $(0, 10)$ only in $f_1$, by 3, so $d^{+} = 3$, and $\mathrm{IGD^{+}}(B') = (9.220 + 3)/2 = 6.110$. Ishibuchi et al. (2015) showed that IGD+ is **weakly** Pareto compliant: if $A$ is better than $B$, IGD+ never ranks $B$ ahead, though it may call them equal.

{{figure: gd-igd-noncompliance.svg | The example of Zitzler and colleagues, with the two reference points as squares. Left: A′ = (2, 5) dominates B′ = (3, 9), and B′ lies in the region A′ dominates, yet B′ is 3.162 from the reference point (0, 10) while A′ is 5.099 from (1, 0), so GD prefers B′. Right: D′ = (2, 1) dominates A′, but its Euclidean distance to (0, 10) is 9.220, which makes IGD prefer A′. Notice that IGD+ counts only how far D′ is worse than (0, 10), which is 2 in f1, and the ranking comes out right.}}

GD and IGD measure distance. The next two indicators ignore the front's location and look only at how the points are arranged.

## Spacing and spread

**Spacing** (Schott, 1995) is the standard deviation of each point's distance to its nearest neighbor, with distance measured in the $L_1$ norm:

$$\mathrm{SP}(A) = \sqrt{\frac{1}{n-1} \sum_{i=1}^{n} (\bar{d} - d_i)^2 }, \qquad d_i = \min_{j \ne i} \sum_{k=1}^{m} \lvert a_{ik} - a_{jk} \rvert,$$

where $\bar{d}$ is the mean of the $d_i$. Zero means perfectly even spacing.

**Example (three fronts with perfect spacing).** A, B and C all have a spacing of zero, because each has equal gaps; D scores $0.612$. Spacing says nothing about where the points are, or how much of the front they cover.

The **spread** $\Delta$ of Deb, Pratap, Agarwal, and Meyarivan (2002), introduced with [[nsga-ii|NSGA-II]], adds the extent of the front. For two objectives, sort the points by $f_1$. Let $d_1, \dots, d_{n-1}$ be the Euclidean distances between consecutive points and $\bar{d}$ their mean. Let $d_f$ and $d_l$ be the distances from the two ends of the true front to the set's two boundary points. Then

$$\Delta = \frac{d_f + d_l + \sum_{i=1}^{n-1} \lvert d_i - \bar{d} \rvert}{d_f + d_l + (n-1)\,\bar{d}}.$$

$\Delta = 0$ for points spaced evenly from end to end. Deb et al. (2002) note that it can exceed 1. It does for D, at $1.2$, because D's uneven gaps make the sum of deviations exceed the denominator's $(n-1)\bar{d}$ term. In units of $\sqrt{2}$, D's five gaps are $0.05, 0.05, 0.05, 0.05$ and $0.8$, with mean $\bar{d} = 1/5 = 0.2$. The deviations sum to $4 \times 0.15 + 0.6 = 1.2$, and the denominator is $5 \times 0.2 = 1$, since D reaches both ends of the front and $d_f = d_l = 0$. As written, $\Delta$ is defined for two objectives, where points can be ordered along the front.

## The ε-indicator

The **additive ε-indicator** asks how far a set must be translated to weakly dominate another. Between two sets,

$$I_{\epsilon+}(A, B) = \max_{\mathbf{b} \in B} \; \min_{\mathbf{a} \in A} \; \max_{1 \le i \le m} (a_i - b_i),$$

the smallest $\epsilon$ such that every point of $B$ is weakly dominated by some point of $A$ moved by $-\epsilon$ in every objective. Zitzler et al. (2003) introduced it together with a multiplicative version, in which the shift is replaced by a factor. As a binary indicator it compares two sets directly. Used against the reference set, $I_{\epsilon+}(A, Z)$ becomes a unary indicator, and it too is weakly Pareto compliant (Ishibuchi et al., 2015). For front A it is 0.1: the reference point $(0.1, 0.9)$, halfway between two points of A, needs a shift of 0.1. Its neighbor $(0, 1)$ exceeds it by $\max(0 - 0.1, 1 - 0.9) = 0.1$, and its neighbor $(0.2, 0.8)$ by $\max(0.2 - 0.1, 0.8 - 0.9) = 0.1$. Every other point of A exceeds it by more, and no reference point needs a larger shift. For C it is 0.2, the shift of 0.1 plus the same gap: each point of C exceeds the corresponding point of A by 0.1 in both objectives.

## The four fronts

Seven indicators have now been defined. Here they are side by side.

| Front | HV | GD | IGD | IGD+ | $I_{\epsilon+}$ | SP | Δ |
|---|---|---|---|---|---|---|---|
| A, even | 0.610 | 0.000 | 0.070 | 0.050 | 0.100 | 0.000 | 0.000 |
| B, clustered | 0.466 | 0.000 | 0.232 | 0.164 | 0.400 | 0.000 | 0.800 |
| C, shifted | 0.400 | 0.141 | 0.162 | 0.162 | 0.200 | 0.000 | 0.167 |
| D, uneven | 0.385 | 0.000 | 0.227 | 0.161 | 0.400 | 0.612 | 1.200 |

{{figure: four-fronts.svg | The four fronts, each with the region it dominates shaded up to the reference point (1.1, 1.1) and the true front dashed. A's staircase hugs the whole front. B's six points cover a fifth of it but still enclose a large block. Notice that C's two outermost points, (0.1, 1.1) and (1.1, 0.1), lie on the edge of the reference box and add nothing, and that D's large gap leaves most of the lower left of the box uncovered.}}

Every indicator puts A first or tied for first, as it should: A is on the front, covers it, and is evenly spaced. Below A they part ways. Ranked from best to worst:

- the hypervolume gives B, C, D;
- IGD gives C, D, B;
- IGD+ gives D, C, B, by margins of a few thousandths;
- spacing calls A, B and C equal and D the worst;
- GD calls A, B and D equal and C the worst.

The opening question, B against C, splits the indicators. The hypervolume, GD and spacing prefer B or call them equal. B lies on the front, and its points, all close to the middle, dominate more area than C's, two of whose points sit on the boundary of the reference box and contribute nothing. IGD, IGD+, the ε-indicator and $\Delta$ prefer C, because C covers the whole front. None of these verdicts contradicts dominance, since B and C are incomparable. They express different preferences, and an indicator chosen after the results are in can make either algorithm the winner.

The script `tools/experiments/evolution/indicators.py` in the site repository computes every number in this article, and `indicators_worked.py` prints the intermediate values in the worked examples.

The demo below computes the hypervolume, GD and IGD of any set of points, with the same reference set and conventions. The presets are the fronts of this article. Some things to try:

- Load B and drag its last point, (0.6, 0.4), along the front toward (1, 0). At $f_1 = 0.8$ the hypervolume has risen from 0.466 to 0.518 and IGD has fallen from 0.232 to 0.167. At $(1, 0)$ both are worse again (0.490 and 0.185), because the point now leaves a gap behind it.
- Add a point inside A's shaded region. It is drawn hollow and changes nothing, because it is dominated. A point just behind the front but in one of the notches of the staircase, such as (0.1, 0.95), is non-dominated and raises the hypervolume.
- Load P, which starts with the reference point at (1.0, 1.0), and switch on the exclusive contributions to see that its end points own nothing. Then raise the reference point past 1.23 and compare with Q at the same reference point.

{{demo: hypervolume-explorer | Click or tap to add a point, drag a point or the reference point (the cross) to move it, or select a point and use the arrow keys (Delete removes it). Filled points are non-dominated; hollow ones are dominated and do not count. The shaded region is the hypervolume, and the readout gives its area with GD and IGD measured against 101 points on the dashed line f1 + f2 = 1.}}

Is the disagreement a defect of these particular indicators, which a better one could fix? Zitzler and colleagues showed that it is not.

## What unary indicators can and cannot say

Zitzler et al. (2003) gave these observations a formal footing. They asked what a comparison of indicator values can prove about the relation between two approximation sets, and proved the following.

- **No unary indicator can decide "better".** There is no unary indicator, and no finite combination of unary indicators, whose values can always show whether one approximation set is better than another. The obstacle is not the choice of indicators; any finite list of numbers loses information that the sets carry.
- **"Not worse" is the best a unary indicator can prove.** The hypervolume is the only unary indicator they knew of that detects, for every pair, that one set is not worse than another: a higher hypervolume rules out the lower set being better. Other indicators, including the unary ε-indicator, at best support the same "not worse" inference.
- **Many indicators prove nothing about dominance.** Diversity indicators, of which spacing and spread are examples, and distance indicators such as GD are neither compatible nor complete with respect to any dominance relation. A set may score better on all of them and still be dominated, as the set $\{(3, 9)\}$ scores better on GD than the set $\{(2, 5)\}$ that dominates it.
- **Detecting dominance needs as many indicators as objectives.** Even to tell whether one objective vector dominates another, a combination of unary indicators needs at least $m$ of them for $m$ objectives.
- **Binary indicators avoid these limits.** An indicator that takes two sets, such as the binary ε-indicator, can detect whether one set is better than another. The price is that the number of values grows with the square of the number of sets compared. For general statements Zitzler et al. (2003) recommend the binary ε-indicator.

Their analysis assumes a single run of each optimizer. With repeated runs, each indicator becomes a distribution of values, and comparisons need statistical tests over runs. That is the same issue that [[significance-testing|significance testing]] addresses in comparing retrieval systems. Reporting several indicators, chosen to match what a decision maker wants from the front, gives a fuller picture than any one of them. When the indicators disagree, the disagreement is information about the trade-offs between algorithms, not noise to be averaged away.

## What we have learned

A quality indicator turns a front into a number by choosing what to value. The hypervolume values the area a set dominates. It is the one common Pareto-compliant indicator, but its verdict can flip with the reference point, as P and Q flip at $r \approx 1.229$, and its exact cost grows steeply with the number of objectives. GD measures only closeness, and gave the narrow front B a perfect zero. IGD measures closeness and coverage from the front's side, and ranked B worst of the four. IGD+ repairs IGD's conflict with dominance, while spacing and spread see only the arrangement of the points. On B against C the indicators split, and no finite set of unary indicators can always settle such a question.

Every indicator encodes a preference. The next article, [[pareto-optimal-ranking-of-optimizers|ranking multi-objective optimizers with Pareto optimality]], follows a recent paper that uses many indicators at once without weighting them, by treating the indicator values themselves as objectives. It also shows that the choice of indicators then decides the ranking.

## References

- Bringmann, K., and Friedrich, T. (2010). Approximating the volume of unions and intersections of high-dimensional geometric objects. *Computational Geometry*, 43(6–7), 601–610.
- Coello Coello, C. A., and Reyes Sierra, M. (2004). A study of the parallelization of a coevolutionary multi-objective evolutionary algorithm. In *MICAI 2004: Advances in Artificial Intelligence*, Lecture Notes in Computer Science 2972, 688–697. Springer.
- Deb, K., Pratap, A., Agarwal, S., and Meyarivan, T. (2002). A fast and elitist multiobjective genetic algorithm: NSGA-II. *IEEE Transactions on Evolutionary Computation*, 6(2), 182–197.
- Ishibuchi, H., Imada, R., Setoguchi, Y., and Nojima, Y. (2018). How to specify a reference point in hypervolume calculation for fair performance comparison. *Evolutionary Computation*, 26(3), 411–440.
- Ishibuchi, H., Masuda, H., Tanigaki, Y., and Nojima, Y. (2015). Modified distance calculation in generational distance and inverted generational distance. In *Evolutionary Multi-Criterion Optimization (EMO 2015)*, Lecture Notes in Computer Science 9019, 110–125. Springer.
- Lacour, R., Klamroth, K., and Fonseca, C. M. (2017). A box decomposition algorithm to compute the hypervolume indicator. *Computers & Operations Research*, 79, 347–360.
- Schott, J. R. (1995). *Fault Tolerant Design Using Single and Multicriteria Genetic Algorithm Optimization*. Master's thesis, Department of Aeronautics and Astronautics, Massachusetts Institute of Technology.
- Van Veldhuizen, D. A. (1999). *Multiobjective Evolutionary Algorithms: Classifications, Analyses, and New Innovations*. PhD dissertation, Air Force Institute of Technology.
- While, L., Bradstreet, L., and Barone, L. (2012). A fast way of calculating exact hypervolumes. *IEEE Transactions on Evolutionary Computation*, 16(1), 86–95.
- Zitzler, E., and Thiele, L. (1998). Multiobjective optimization using evolutionary algorithms: A comparative case study. In *Parallel Problem Solving from Nature (PPSN V)*, Lecture Notes in Computer Science 1498, 292–301. Springer.
- Zitzler, E., and Thiele, L. (1999). Multiobjective evolutionary algorithms: A comparative case study and the strength Pareto approach. *IEEE Transactions on Evolutionary Computation*, 3(4), 257–271.
- Zitzler, E., Thiele, L., Laumanns, M., Fonseca, C. M., and Grunert da Fonseca, V. (2003). Performance assessment of multiobjective optimizers: An analysis and review. *IEEE Transactions on Evolutionary Computation*, 7(2), 117–132.
