---
title: Weighted Sums and the ε-Constraint Method
summary: Classical scalarization of multi-objective problems. Why a weighted sum of objectives reaches only the points of the front on the lower boundary of its convex hull, and spreads them unevenly even then; the ε-constraint method; Tchebycheff and achievement scalarizing functions; and when solving scalarized problems beats an evolutionary multi-objective algorithm, with a sweep of all three methods on ZDT1 and ZDT2.
tags: evolutionary computation, multi-objective optimization, scalarization, optimization
parent: multi-objective-optimization
---

Minimizing a weighted sum $\sum_i w_i f_i$ with nonnegative weights returns a weakly Pareto-optimal point, Pareto optimal if every weight is positive. It reaches exactly the front points on the lower-left boundary of the front's convex hull. On the nonconvex front $f_2 = 1 - f_1^2$ (ZDT2) that is only the two ends. On the convex ZDT1 front it reaches every point but unevenly: of 101 evenly spaced weights, 39 land in $f_1 < 0.1$ and 34 on the endpoint $f_1 = 1$. Its answer also depends on units: with the cantilever beam's weight in grams, every $w \ge 0.0092$ returns the lightest beam. The ε-constraint method and the weighted Tchebycheff function reach every Pareto-optimal point, convex or not. With eleven parameter values on ZDT1 and ZDT2, augmented Tchebycheff spread its points most evenly.

The designer of the [[pareto-dominance|cantilever beam]] wants one beam, not a whole front. The obvious way to get one is to add the two objectives with weights and hand the sum to a single-objective solver. Now take two other objectives, both to be minimized, whose best trade-offs lie on the curve $f_2 = 1 - f_1^2$ for $0 \le f_1 \le 1$, and minimize $w f_1 + (1 - w) f_2$. Trying eleven evenly spaced weights, $w = 0, 0.1, \dots, 1$, gives eleven single-objective problems. Solving each exactly returns exactly two distinct answers: $(f_1, f_2) = (1, 0)$ for every $w < 0.5$, and $(0, 1)$ for every $w > 0.5$. At $w = 0.5$ the two ends tie. No choice of weights, however fine the sweep, reaches any of the trade-offs in between. Why does the most natural way of combining objectives miss almost the whole front? Because a weighted sum is linear. Its level sets are straight lines, and a straight line pushed toward the origin last touches this curve, which bulges away from the origin, only at an end. Bounding one objective and minimizing the other, or minimizing the largest weighted deviation from a reference point, reaches the points in between.

Turning a multi-objective problem into one or more single-objective problems is called **scalarization**. It is the classical approach, much older than [[multi-objective-evolutionary-algorithms|multi-objective evolutionary algorithms]], and it is still often the right one. Different scalarizations reach different parts of the [[pareto-dominance|Pareto-optimal front]], and the example above shows the best known failure.

Here is the route. First we set out what a good scalarization should do. Then we take the weighted sum apart: its geometry, why it reaches only the convex parts of a front, why it spreads points unevenly, and why its answer depends on units. Next come two methods that avoid the failure, the ε-constraint method and Tchebycheff functions, and a sweep of all three on two standard test problems. Finally we list the situations in which scalarization beats an evolutionary algorithm. The article assumes the definitions of [[pareto-dominance|Pareto dominance and Pareto optimality]], and it uses the cantilever beam from there as its second example.

## Scalarization

A scalarization replaces the vector of objectives $\mathbf{f} = (f_1, \dots, f_M)$ by a single function $s(\mathbf{f}(\mathbf{x}); \mathbf{p})$. The parameters $\mathbf{p}$ are weights, bounds or a reference point, and any single-objective method can minimize the result. One solve yields one point, and a representative set of points on the front comes from solving again with different parameters.

Used this way, a scalarization is an a posteriori method in the sense of [[pareto-dominance|Pareto dominance]]: the points come first and the choice afterwards (Miettinen, 1999, Part II, ch. 3). The same scalarizations can also be used a priori, with parameters that encode the decision maker's preferences, to produce a single answer.

Three properties decide whether a scalarization is useful:

- its minimizers should be Pareto optimal, or at least weakly Pareto optimal;
- every Pareto-optimal point should be the minimizer for some choice of parameters;
- the parameters should control where on the front the solution lands, so that evenly spaced parameters give a reasonably even spread of points.

The weighted sum has the first property, has the second only for convex problems, and lacks the third.

## The weighted sum

The **weighted sum** method solves

$$\min_{\mathbf{x} \in S} \; \sum_{i=1}^{M} w_i f_i(\mathbf{x}), \qquad w_i \ge 0, \quad \sum_{i=1}^{M} w_i = 1.$$

Its basic results are these (Miettinen, 1999, Part II, §3.1.1). A minimizer is weakly Pareto optimal whenever the weights are nonnegative. It is Pareto optimal if all weights are positive or if the minimizer is unique. Conversely, if the problem is convex (convex objectives on a convex feasible set), every Pareto-optimal point minimizes the weighted sum for some nonnegative weights.

The geometry explains both results. In objective space, with two objectives, the points of equal weighted sum $w_1 f_1 + w_2 f_2 = c$ form a straight line with slope $-w_1 / w_2$. Minimizing the sum means sliding that line toward the origin, keeping its slope, until it last touches the attainable set $Z$. The touching point is the solution, and the weights fix only the direction of the line. A point is reachable exactly when some line touches $Z$ there and has all of $Z$ on one side.

Two worked cases show the picture in numbers. Take $w = 0.5$, so the lines have slope $-1$.

- On the convex front $f_2 = 1 - \sqrt{f_1}$, the sum along the front is $0.5 f_1 + 0.5 (1 - \sqrt{f_1})$. Its derivative with respect to $f_1$ is $0.5 - 0.25 / \sqrt{f_1}$, which is zero at $\sqrt{f_1} = 0.5$. The minimizer is $(f_1, f_2) = (0.25, 0.5)$ and the minimum is $0.375$. The line $0.5 f_1 + 0.5 f_2 = 0.375$ touches the front there and nowhere else. Since the front is convex, the line lies below it everywhere else.
- On the nonconvex front $f_2 = 1 - f_1^2$, the sum along the front is $0.5 f_1 + 0.5 (1 - f_1^2)$. Its second derivative is $-1$, so it is a concave function of $f_1$ and has no interior minimum: its smallest value on $[0, 1]$ is at an end. Both ends give $0.5$, and the midpoint $f_1 = 0.5$ gives $0.625$, which is worse. The line $0.5 f_1 + 0.5 f_2 = 0.5$ is the chord from $(0, 1)$ to $(1, 0)$.

The same holds for every $w$ on the nonconvex front. The second derivative of $w f_1 + (1 - w)(1 - f_1^2)$ is $-2(1 - w) \le 0$, so only the ends can win. At $w = 0.3$ the end values are $0.70$ at $f_1 = 0$ and $0.30$ at $f_1 = 1$, and $(1, 0)$ wins outright.

**Example (the other end at $w = 0.7$).** On the same nonconvex front, $w = 0.7$ selects the other end, $(0, 1)$: the sum is $0.7 \cdot 0 + 0.3 \cdot 1 = 0.30$ at $f_1 = 0$ and $0.7 \cdot 1 + 0.3 \cdot 0 = 0.70$ at $f_1 = 1$. Raising $w$ past 0.5 makes $f_1$ expensive, and the solution jumps from one end of the front to the other with nothing in between.

{{figure: weighted-sum-geometry.svg | Level lines of the weighted sum, with the attainable set shaded. Left: on the convex ZDT1 front, the line of slope −1 (w = 0.5) slides toward the origin until it touches the front at (0.25, 0.5). Right: on the nonconvex ZDT2 front, the w = 0.5 line is the chord between the two ends and touches the front only there, and the w = 0.3 line touches only (1, 0). Notice the shaded lens between the chord and the curve: the interior of the front lies behind the chord for every slope and is never reached.}}

### Why only the convex hull is reachable

The **convex hull** of the front is the smallest convex set containing it: the front together with every mixture of its points. A front point can be reached only if no point of that hull is better than it in both objectives, that is, only if it lies on the lower-left boundary of the hull, the part facing the ideal point. Points of a concave stretch of the front, such as the curve in the opening example, lie on the far side of the hull. They sit behind the chord that joins the ends of the stretch, and they cannot be reached.

Here is the idea: a weighted sum is linear, so its value at any point of a chord lies between its values at the chord's two ends. A front point that sits behind the chord must then lose to one of those ends, whatever the weights.

**The formal version.** The statement proved here, for two objectives, is that a front point behind a chord is unreachable. Let $\mathbf{p}$ be a point on the front. Suppose there are attainable points $\mathbf{a}$ and $\mathbf{b}$ and a $\lambda \in (0, 1)$ such that the point $\mathbf{q} = \lambda \mathbf{a} + (1 - \lambda)\mathbf{b}$ on the segment between them lies below and to the left of $\mathbf{p}$: $q_1 < p_1$ and $q_2 < p_2$. The point $\mathbf{q}$ need not be attainable. Take any weights $w_1, w_2 \ge 0$, not both zero. Then $\mathbf{w} \cdot \mathbf{p} - \mathbf{w} \cdot \mathbf{q} = w_1 (p_1 - q_1) + w_2 (p_2 - q_2)$ is positive, because both differences are positive and at least one weight is. The weighted sum is linear, so its value at $\mathbf{q}$ is the same mixture of its values at $\mathbf{a}$ and $\mathbf{b}$, and a mixture of two numbers is at least the smaller of them:

$$\mathbf{w} \cdot \mathbf{p} > \mathbf{w} \cdot \mathbf{q} = \lambda\, \mathbf{w} \cdot \mathbf{a} + (1 - \lambda)\, \mathbf{w} \cdot \mathbf{b} \ge \min(\mathbf{w} \cdot \mathbf{a}, \mathbf{w} \cdot \mathbf{b}).$$

Either $\mathbf{a}$ or $\mathbf{b}$ has a smaller weighted sum than $\mathbf{p}$, whatever the weights, so $\mathbf{p}$ is never the minimizer. Nothing changes when $\mathbf{q}$ is a mixture of more than two attainable points, $\mathbf{q} = \sum_j \lambda_j \mathbf{a}_j$ with $\lambda_j \ge 0$ summing to 1. Linearity gives $\mathbf{w} \cdot \mathbf{q} = \sum_j \lambda_j\, \mathbf{w} \cdot \mathbf{a}_j \ge \min_j \mathbf{w} \cdot \mathbf{a}_j$, and $\mathbf{w} \cdot \mathbf{p} > \mathbf{w} \cdot \mathbf{q}$ as before, so one of the $\mathbf{a}_j$ has a smaller weighted sum than $\mathbf{p}$. $\blacksquare$

This is the "only" half of the picture: a front point with a point of the hull strictly below and to its left is never reached. The other half holds as well. Every front point on the lower-left boundary of the hull, that is, every front point with no point of the hull smaller than it in every objective, minimizes the weighted sum for some weights. The proof works for any number of objectives.

**The converse.** Let $\mathbf{p}$ be a front point such that no point of the hull is smaller than $\mathbf{p}$ in every objective. Let $K$ be the set of all points $\mathbf{h} + \mathbf{d}$, where $\mathbf{h}$ is a point of the hull of $Z$ and every $d_i \ge 0$: the hull with everything above and to the right of it added. $K$ is convex, because a mixture of two such points is a mixture of two hull points plus a mixture of two vectors with nonnegative components. The point $\mathbf{p}$ lies in $K$ but not in its interior. If it lay in the interior, the point $(p_1 - t, \dots, p_M - t)$ would lie in $K$ for some small $t > 0$. It would then equal $\mathbf{h} + \mathbf{d}$ for a hull point $\mathbf{h}$, and $h_i \le p_i - t < p_i$ for every $i$, against the assumption. So $\mathbf{p}$ is a boundary point of the convex set $K$. By the supporting hyperplane theorem (Boyd and Vandenberghe, 2004, §2.5.2), there is a nonzero vector $\mathbf{a}$ with $\mathbf{a} \cdot \mathbf{k} \le \mathbf{a} \cdot \mathbf{p}$ for every $\mathbf{k} \in K$. Put $\mathbf{w} = -\mathbf{a}$, so that $\mathbf{w} \cdot \mathbf{p} \le \mathbf{w} \cdot \mathbf{k}$ for every $\mathbf{k} \in K$. Each $w_i$ is nonnegative: the point $\mathbf{p} + t\,\mathbf{e}_i$, which is $\mathbf{p}$ with $t \ge 0$ added to its $i$-th coordinate, lies in $K$, so $\mathbf{w} \cdot \mathbf{p} \le \mathbf{w} \cdot \mathbf{p} + t\,w_i$. Since $\mathbf{w}$ is nonzero, its components have a positive sum, and dividing by that sum keeps the inequality and makes the weights sum to 1. Every attainable point lies in $K$, so $\mathbf{w} \cdot \mathbf{p} \le \mathbf{w} \cdot \mathbf{z}$ for every $\mathbf{z} \in Z$: the point $\mathbf{p}$ minimizes the weighted sum with these weights. $\blacksquare$

Some of the weights found this way may be zero, and $\mathbf{p}$ may tie with other points. That is why a weighted-sum minimizer is guaranteed only to be weakly Pareto optimal when a weight is zero. For convex problems the converse is the result of Miettinen (1999, Part II, §3.1.1) quoted above. For this article's convex front, the second half of the check below finds the weight of each point directly.

**The check.** On the curve $f_2 = 1 - f_1^2$, an interior point $(t, 1 - t^2)$ with $0 < t < 1$ lies behind the chord from $(0, 1)$ to $(1, 0)$. The chord point $\mathbf{q} = (t - \delta, 1 - t + \delta)$, which has $\lambda = 1 - t + \delta$, is strictly to its left for every $\delta > 0$. It is strictly below it when $1 - t + \delta < 1 - t^2$, that is $\delta < t(1 - t)$. Any $\delta$ between 0 and $t(1 - t)$ serves, and such a $\delta$ also keeps $\lambda$ between 0 and 1. So the argument applies to every interior point, with $\mathbf{a} = (0, 1)$ and $\mathbf{b} = (1, 0)$. Only the two ends survive, as the opening sweep found.

On the convex curve $f_2 = 1 - \sqrt{f_1}$ every point is reached. Write $t = \sqrt{f_1}$. Minimizing along the front is enough: for these test problems every attainable point lies on or above the front point with the same $f_1$ (shown in the sweep section below), and the weighted sum does not decrease when $f_2$ rises with $f_1$ fixed. The derivative of the sum $w f_1 + (1 - w)(1 - \sqrt{f_1})$ with respect to $f_1$ is $w - (1 - w)/(2t)$, which is zero exactly when $w = 1/(1 + 2t)$. The second derivative, $(1 - w)/(4 f_1^{3/2})$, is positive for $w < 1$, so that stationary point is the minimizer. Each front point with $0 < t \le 1$ is therefore the minimizer for the weight $w = 1/(1 + 2t)$, which runs from $1/3$ at $t = 1$ toward 1 as $t$ falls to 0. The remaining point $(0, 1)$ is the minimizer for $w = 1$, where the sum is $f_1$ alone. For $t = 0.5$ the weight is $1/2$, the case worked above. Das and Dennis (1997) gave the geometric argument for why weighted sums reach all parts of the front only when it is convex. They also examined the mechanism behind the uneven spread described next.

A natural reaction is that a better solver would find the interior points. It would not: the failure is not a defect of a particular optimizer. An exact solver finds the right answer to the weighted-sum problem every time. The question it answers is the wrong one for a nonconvex front.

The same effect appears inside evolutionary algorithms that aggregate objectives with weights. Zitzler, Deb, and Thiele (2000) tested three algorithms based on weighted aggregation or on separate objectives. On their nonconvex test function, all three had difficulty finding intermediate solutions. The authors attributed this to linear combinations of objectives preferring solutions that are strong in at least one objective.

### Uneven spread under even weights

Even on a convex front, evenly spaced weights do not give evenly spaced points (Das and Dennis, 1997). The reason is that a weight vector selects a slope, and the front's slope changes at different rates in different places.

- Where the front bends sharply, a wide range of slopes is concentrated in a small region, and many weights land there.
- Where it is nearly straight, a small range of slopes covers a long stretch, and few weights land there.

The front $f_2 = 1 - \sqrt{f_1}$ shows this exactly. Setting the derivative of $w f_1 + (1 - w)(1 - \sqrt{f_1})$, which is $w - (1 - w)/(2\sqrt{f_1})$, to zero gives $\sqrt{f_1} = (1 - w)/(2w)$, the relation of the check above solved for $f_1$:

$$f_1 = \left(\frac{1 - w}{2w}\right)^2.$$

This exceeds 1 exactly when $1 - w > 2w$, that is for $w < 1/3$, and equals 1 at $w = 1/3$. For those weights the derivative is negative on the whole front, the sum falls all the way to the end, and the minimizer is $f_1 = 1$. At $w = 0$ the sum is $f_2$ alone, with the same minimizer.

**Example (101 evenly spaced weights).** In a sweep of 101 weights, $w = 0, 0.01, \dots, 1$, thirty-nine land in the first tenth of the front, $0 \le f_1 < 0.1$, where even spacing of the weights might suggest about a tenth of them. The script `scalarization.py`, described below, counts where each weight's minimizer lies: 34 weights land on the single endpoint $f_1 = 1$, 8 land in $0.5 \le f_1 < 1$, 20 in $0.1 \le f_1 < 0.5$, and 39 in $0 \le f_1 < 0.1$. The formula gives the same counts. The endpoint receives $w = 0, 0.01, \dots, 0.33$, the 34 weights below $1/3$. The first tenth receives the weights with $(1 - w)/(2w) < \sqrt{0.1}$, that is $w > 1/(1 + 2\sqrt{0.1}) = 0.6126$: the 39 weights from 0.62 to 1. Half the range of $f_1$ receives 8 distinct solutions; the first tenth receives 39.

Rescaling the objectives changes which weights land where but does not remove the effect. Any rescaling of a curved front still has slopes concentrated somewhere. Das and Dennis (1998) later proposed normal-boundary intersection to obtain an even spread. It spaces points evenly on the convex hull of the single-objective optima and intersects the front with lines normal to that hull.

### Units decide what a weight means

A weight multiplies a quantity measured in some unit, so the same weight means different things in different units. Back to the cantilever beam, whose front is $f_2 = K / f_1^2$ with $K = 0.3940$, weight $f_1$ in kilograms between 0.4394 and 3.0631, and deflection $f_2$ in millimeters. Minimizing $w f_1 + (1 - w) K / f_1^2$, the derivative $w - 2(1 - w) K / f_1^3$ vanishes at

$$f_1 = \left( \frac{2 (1 - w) K}{w} \right)^{1/3},$$

clipped to the front's range. Changing units changes the expression in the brackets:

- measuring weight in grams multiplies $f_1$ by 1000 inside the sum. The sum is then $1000 w f_1 + (1 - w) K / f_1^2$, with $f_1$ still in kilograms. Its derivative $1000 w - 2(1 - w) K / f_1^3$ vanishes at $f_1^3 = 2(1 - w)K / (1000 w)$: the expression in the brackets is divided by 1000;
- normalizing each objective by its range on the front, as described in [[pareto-dominance|Pareto dominance]], divides $f_1$ by the weight range $R_1 = 2.6237$ kg and $f_2$ by the deflection range $R_2 = 1.9989$ mm. Subtracting the ideal values only adds a constant. The derivative $w / R_1 - 2(1 - w) K / (R_2 f_1^3)$ vanishes at $f_1^3 = 2(1 - w) K R_1 / (w R_2)$: the expression in the brackets is multiplied by $R_1 / R_2 = 2.6237 / 1.9989 = 1.3126$.

In each case the second derivative, a positive multiple of $(1 - w) K / f_1^4$, is positive for $w < 1$, so the stationary point is the minimizer whenever it lies within the front's range.

The script `tools/experiments/evolution/scalarization_beam.py` evaluates the closed form. It confirms each value by direct search over 2,000,001 evenly spaced beam weights $f_1$ along the front. Whatever units the sum uses, the table reports the chosen beam in kilograms and millimeters, rounded to four decimals:

| $w$ | kg and mm: weight, deflection | normalized: weight, deflection | g and mm: weight |
|---|---|---|---|
| 0.1 | 1.9212, 0.1067 | 2.1035, 0.0890 | 0.4394 |
| 0.3 | 1.2251, 0.2625 | 1.3413, 0.2190 | 0.4394 |
| 0.5 | 0.9236, 0.4618 | 1.0113, 0.3852 | 0.4394 |
| 0.7 | 0.6964, 0.8124 | 0.7625, 0.6777 | 0.4394 |
| 0.9 | 0.4440, 1.9981 | 0.4862, 1.6668 | 0.4394 |

Kilograms and normalized units give similar answers here, because the two objectives happen to have ranges of similar size. In grams, the weight term swamps the deflection term, and every $w$ from 0.0092 upward returns the lightest beam. The stationary point falls at or below the lightest weight, 0.4394 kg, once $2(1 - w)K / (1000 w) \le 0.4394^3 = 0.0848$. With unrounded values that is $(1 - w)/w \le 107.6$, or $w \ge 1/108.6 = 0.0092$. Nothing about the beam changed; only the unit did. Normalizing before weighting removes the dependence on units, but the weights still express a trade-off between normalized quantities, which a decision maker has to interpret.

{{figure: beam-units.svg | The beam's Pareto front with the weighted-sum solutions for w = 0.1, 0.3, 0.5, 0.7 and 0.9. In kilograms and millimeters (circles, labeled with w) and in normalized units (squares) the five weights spread along the front. Notice that with weight measured in grams, all five land on the lightest beam (triangle).}}

So the weighted sum misses nonconvex stretches, crowds its points, and depends on units. The next two sections describe scalarizations that reach every Pareto-optimal point.

## The ε-constraint method

The **ε-constraint method**, usually credited to Haimes, Lasdon, and Wismer (1971), keeps one objective and turns the others into constraints:

$$\min_{\mathbf{x} \in S} \; f_\ell(\mathbf{x}) \quad \text{subject to} \quad f_j(\mathbf{x}) \le \varepsilon_j \text{ for all } j \ne \ell.$$

Its results are these (Miettinen, 1999, Part II, §3.2.1). Every minimizer is weakly Pareto optimal, and a unique minimizer is Pareto optimal. A point $\mathbf{x}^*$ is Pareto optimal if and only if it solves the ε-constraint problem for every choice of $\ell$, with $\varepsilon_j = f_j(\mathbf{x}^*)$. In particular, every Pareto-optimal point can be found, whether or not the problem is convex.

Geometrically, the constraint cuts off the part of objective space beyond $\varepsilon$, and the minimizer is the best remaining point in the kept objective. Nothing in that operation depends on the front's curvature.

On the nonconvex front $f_2 = 1 - f_1^2$, keeping $f_2$ and bounding $f_1 \le 0.5$ asks for the lowest $f_2$ among points with $f_1$ at most 0.5. Since $f_2$ falls as $f_1$ rises along the front, the answer sits on the bound: $(0.5, 0.75)$. It is a point in the middle of the stretch that no weighted sum can reach.

{{figure: epsilon-constraint.svg | The ε-constraint method on the nonconvex ZDT2 front with ε = 0.5. The constraint f1 ≤ 0.5 removes the gray part of objective space. Notice that minimizing f2 over what remains moves straight down the line f1 = 0.5 to the front at (0.5, 0.75), in the middle of the stretch the weighted sum misses.}}

The constraint form is also how engineers often state the problem in the first place. For the cantilever beam, "the lightest beam that deflects at most $\varepsilon$" keeps weight as the objective and bounds deflection. The example of the stiffest beam of at most 1 kg in [[pareto-dominance|Pareto dominance]] was the same method with the roles exchanged. Any feasible beam with $l > 200$ mm is beaten by the beam of the same diameter at $l = 200$ mm, which is feasible, lighter and deflects less, so it also meets the bound ([[pareto-dominance|Pareto dominance]], the worked beam). The lightest beam that meets the bound therefore lies on the front. On the front $f_2 = 0.3940 / f_1^2$, deflection falls as weight rises. So, for a bound within the front's range, the lightest beam that deflects at most $\varepsilon$ deflects exactly $\varepsilon$: the bound is active at the optimum. Solving $0.3940 / f_1^2 = \varepsilon$ gives $f_1 = \sqrt{0.3940 / \varepsilon}$. The diameter at $l = 200$ mm follows from the weight, $d = \sqrt{4 f_1 / (\rho \pi l)}$.

**Example (halving the allowed deflection).** If the allowed deflection is halved, the weight of the lightest beam grows by the factor $\sqrt{2} = 1.414$, since the weight is proportional to $1 / \sqrt{\varepsilon}$. The table, from `scalarization_beam.py`, shows the factor in each halving from 2 mm down to 0.25 mm, for example $0.6277 / 0.4438 = 1.414$:

| ε (mm) | Weight (kg) | Diameter (mm) |
|---|---|---|
| 2.00 | 0.4438 | 19.03 |
| 1.00 | 0.6277 | 22.63 |
| 0.50 | 0.8877 | 26.92 |
| 0.25 | 1.2553 | 32.01 |
| 0.10 | 1.9849 | 40.25 |
| 0.05 | 2.8070 | 47.86 |

A bound of 2.0409 mm or more, the nadir deflection, returns the lightest feasible beam. A bound below 0.0420 mm, the ideal deflection, has no feasible solution.

The method has its own costs.

- **The bounds must lie within the front's range**, between the [[pareto-dominance|ideal and nadir]] values. A bound below the ideal value makes the problem infeasible, and one above the nadir value has no effect.
- **Grids grow fast.** With $M$ objectives, a grid of $k$ values per constrained objective needs $k^{M-1}$ solves, many of them infeasible or redundant.
- **Subproblems get harder.** The added constraints make each subproblem harder for some solvers than an unconstrained one.
- **Spacing is uneven along the front.** Even spacing of $\varepsilon$ gives even spacing in the constrained objective, not along the front, so steep parts of the front are sampled sparsely.

## Tchebycheff and achievement scalarizing functions

The ε-constraint method reaches every point but asks for bounds. A third family keeps weights and still reaches nonconvex stretches, by measuring distance to a reference point rather than a weighted total. The **weighted Tchebycheff** problem minimizes the largest weighted deviation from a utopian point $\mathbf{z}^{**}$, slightly better than the ideal point in every objective:

$$\min_{\mathbf{x} \in S} \; \max_{i = 1, \dots, M} \; w_i \big(f_i(\mathbf{x}) - z_i^{**}\big).$$

Its level sets are the corners of boxes centered on the reference point, not straight lines, so they can reach into a concave stretch of the front. Every Pareto-optimal point is a solution for some positive weights, convex or not, but a solution may be only weakly Pareto optimal (Miettinen, 1999, Part II, §3.4).

Adding a small term $\rho \sum_i (f_i - z_i^{**})$, with $\rho > 0$, gives the **augmented Tchebycheff** problem, whose solutions are Pareto optimal. The price is reach: for a given $\rho$, Pareto-optimal points where the trade-off rate between objectives is very large may no longer be reachable (Miettinen, 1999, Part II, §3.4).

**Solving it by hand.** Here is the idea in one sentence: with equal weights, the largest deviation is smallest where the two deviations are equal. Take $w_1 = w_2 = 0.5$ and the reference point at the ideal point $(0, 0)$, as in the sweep below. The problem is to minimize $0.5 \max(f_1, f_2)$ over the attainable set. Minimizing along the front is enough here too: every attainable point lies on or above the front point with the same $f_1$ (shown in the sweep section below), and $\max(f_1, f_2)$ does not decrease when $f_2$ rises with $f_1$ fixed. Moving along the front from $(0, 1)$ to $(1, 0)$, $f_1$ rises while $f_2$ falls. Before the point where they are equal, the larger of the two is $f_2$, which is still falling. After it, the larger is $f_1$, which is rising. So the larger of the two is smallest where they are equal. The solution lies where the front crosses the diagonal $f_1 = f_2$.

- On $f_2 = 1 - f_1^2$, setting $f_1 = 1 - f_1^2$ gives $f_1^2 + f_1 - 1 = 0$, whose positive root is $f_1 = (\sqrt{5} - 1)/2 = 0.6180$.
- On $f_2 = 1 - \sqrt{f_1}$, substituting $t = \sqrt{f_1}$ gives $t^2 + t - 1 = 0$, the same equation. So $t = 0.6180$ and $f_1 = t^2 = 0.3820$.

Other weights tilt the diagonal: the corner of the level set moves along the ray $w_1 f_1 = w_2 f_2$. On these two fronts, the solution for positive weights is where that ray meets the front, whatever the front's curvature. The argument is the one just given. Along the front $w_1 f_1$ rises continuously from 0 to $w_1$ and $w_2 f_2$ falls continuously from $w_2$ to 0, so they are equal at exactly one point, and the larger of the two is smallest there. Curvature played no part: the argument used only that one objective rises as the other falls along a front without breaks.

{{figure: tchebycheff.svg | The weighted Tchebycheff method on the nonconvex ZDT2 front with equal weights and reference point (0, 0). Its level sets are L-shaped: the upper and right edges of squares whose lower-left corner is the reference point, so their outer corners lie on the diagonal (dotted). Notice that shrinking the square until it last touches the attainable set stops at (0.618, 0.618), where the diagonal meets the front, a point the weighted sum cannot reach.}}

Wierzbicki (1980) generalized this into **achievement scalarizing functions**. The decision maker supplies a reference point $\mathbf{q}$ of aspiration levels, the objective values he or she would like to reach. The method minimizes a function such as

$$s(\mathbf{f}; \mathbf{q}) = \max_{i} \, w_i (f_i - q_i) + \rho \sum_i w_i (f_i - q_i).$$

The reference point may be attainable or not.

- If it is unattainable, the minimizer is a Pareto-optimal point that comes as close to the aspirations as the problem allows.
- If it is attainable and $\rho = 0$, the minimizer is at least as good as it in every objective with a positive weight. The point $\mathbf{q}$ itself scores $s = 0$, so the minimum is at most 0, and then $w_i (f_i - q_i) \le 0$, that is $f_i \le q_i$, for each such objective. With $\rho > 0$ the augmentation term can trade a small loss in one objective for a larger gain in the others. With $w = (1, 1)$, $\rho = 0.1$ and $\mathbf{q} = (0, 0)$, for example, a point with objectives $(0.05, -1)$ scores $0.05 + 0.1 \times (0.05 - 1) = -0.045$, below the 0 of $\mathbf{q}$, although it is worse than $\mathbf{q}$ in $f_1$.

Moving the reference point moves the solution in a predictable way. That is why these functions underlie many interactive methods (Miettinen, 1999, Part II, §3.5).

## The sweep on ZDT1 and ZDT2

The two fronts used so far come from standard test problems. This section gives each of the three methods the same budget of eleven solves on both, and compares where the solutions land.

Zitzler, Deb, and Thiele (2000) defined six two-objective test functions, $T_1$ to $T_6$, now known as ZDT1 to ZDT6. The first two have $m = 30$ variables in $[0, 1]$ and share a structure:

$$f_1 = x_1, \qquad g = 1 + \frac{9}{m - 1} \sum_{i=2}^{m} x_i, \qquad f_2 = g \cdot h(f_1, g),$$

with $h = 1 - \sqrt{f_1 / g}$ for ZDT1 and $h = 1 - (f_1/g)^2$ for ZDT2. The Pareto-optimal set is $x_2 = \dots = x_m = 0$, where $g = 1$, so the fronts are $f_2 = 1 - \sqrt{f_1}$ (convex) and $f_2 = 1 - f_1^2$ (nonconvex), the curves used above. They are mirror images of each other under the reflection $(f_1, f_2) \mapsto (1 - f_2, 1 - f_1)$. It sends the ZDT1 point $(f_1, 1 - \sqrt{f_1})$ to $(\sqrt{f_1}, 1 - f_1)$, which is the ZDT2 point $(u, 1 - u^2)$ with $u = \sqrt{f_1}$. A reflection preserves lengths, so both fronts have the same arc length, 1.4789.

For each fixed $x_1$, $f_2$ increases with $g$. For ZDT1, $f_2 = g - \sqrt{f_1 g}$, whose derivative with respect to $g$ is $1 - \tfrac{1}{2}\sqrt{f_1 / g}$, at least $\tfrac{1}{2}$ since $f_1 \le 1 \le g$. For ZDT2, $f_2 = g - f_1^2 / g$, whose derivative is $1 + f_1^2 / g^2$. None of the three scalarized functions below decreases when $f_2$ increases with $f_1$ fixed, and the ε-constraint restricts $f_1$ only. So every scalarized problem here has a minimizer with $g = 1$ and reduces to a one-variable problem in $x_1$.

The script `tools/experiments/evolution/scalarization.py` in the site repository solves each scalarized problem by evaluating it at 1,000,001 evenly spaced values of $x_1$ and taking the minimizer. It runs each method with eleven parameter values $k/10$, $k = 0, \dots, 10$:

- weights $w$ for the weighted sum $w f_1 + (1-w) f_2$;
- bounds $\varepsilon$ for minimizing $f_2$ subject to $f_1 \le \varepsilon$;
- weights $w$ for the augmented Tchebycheff function $\max(w f_1, (1 - w) f_2) + 10^{-4}(f_1 + f_2)$, with reference point $(0, 0)$, the ideal point.

"Largest gap" is the longest stretch of the front, as a percentage of its arc length, between consecutive distinct solutions or between a solution and an end of the front.

| Method | ZDT1 distinct points | ZDT1 largest gap | ZDT2 distinct points | ZDT2 largest gap |
|---|---|---|---|---|
| Weighted sum | 8 | 34.1% | 2 | 100.0% |
| ε-constraint | 11 | 22.7% | 11 | 14.5% |
| Augmented Tchebycheff | 11 | 20.1% | 11 | 12.0% |

{{figure: scalarization-sweep.svg | Where eleven evenly spaced parameter values land on each front, one row per method. Notice that the weighted sum bunches its eight distinct ZDT1 solutions near f1 = 0 and reaches only the two ends of ZDT2. The ε-constraint points are evenly spaced in f1, so they thin out where the front is steep. The Tchebycheff points are the most evenly spread along both curves.}}

Read the table method by method.

- **Weighted sum.** On the convex front it reaches eight distinct points. Four weights ($w \le 0.3$) all give the endpoint $(1, 0)$. The others give $f_1$ = 0.5625, 0.25, 0.1111, 0.0459, 0.0156, 0.0031 and 0, crowding toward $f_1 = 0$. On the nonconvex front it reaches only the two endpoints, so the gap between them is the whole front.
- **ε-constraint.** It reaches $f_1 = \varepsilon$ exactly on both problems. That is even in $f_1$, but it leaves the largest gap where the front is steepest: near $f_1 = 0$ on ZDT1, where $f_2$ falls from 1 to 0.6838 between the first two points, and near $f_1 = 1$ on ZDT2.
- **Tchebycheff.** Its weights give the most even spread of the three on both fronts. With equal weights its solution is the point where $f_1 = f_2$: 0.3820 on ZDT1 and 0.6180 on ZDT2, as derived by hand above. These are $1/\varphi^2$ and $1/\varphi$ for the golden ratio $\varphi = (1 + \sqrt{5})/2$, since $1/\varphi = (\sqrt{5} - 1)/2$. The mirror symmetry maps them onto each other: $(0.3820, 0.3820) \mapsto (1 - 0.3820, 1 - 0.3820) = (0.6180, 0.6180)$.

## When scalarization beats an evolutionary algorithm

An evolutionary multi-objective algorithm such as [[nsga-ii|NSGA-II]] approximates the whole front in one run, without assumptions about its shape. Scalarization finds one point per solve, but each solve can use any single-objective method, including gradient-based methods with fast convergence and optimality conditions that certify the result. The comparison favors scalarization in several situations.

- **The preferences are known.** If the decision maker can state weights, bounds or a reference point before the search, one scalarized solve answers the question. Approximating the whole front only to discard most of it wastes evaluations.
- **The problem is smooth and well behaved.** For differentiable objectives and constraints, a gradient-based solver typically reaches each Pareto-optimal point to high accuracy in few evaluations, and a convex problem has no local fronts to trap it. An evolutionary algorithm converges to the front only approximately and gives no certificate that it has arrived.
- **Only a few points are needed.** With two or three objectives, a handful of ε-constraint or Tchebycheff solves may describe the front well enough, especially with an exact solver. A population-based method must evaluate many solutions to make its front converge.

The evolutionary approach has the advantage in the opposite cases (Deb, 2001; Eiben and Smith, 2015, ch. 12):

- black-box or multimodal objectives, where single-objective solvers also stall in local optima;
- fronts that are nonconvex or disconnected;
- many points wanted at once;
- preferences that are unclear until the trade-offs are seen.

The two approaches also combine. MOEA/D (Zhang and Li, 2007) decomposes a multi-objective problem into many scalar subproblems, using weighted sums, Tchebycheff functions or a boundary-intersection method, and optimizes them together in one population. [[multi-objective-evolutionary-algorithms|Multi-objective evolutionary algorithms]] describes how. A common practical pattern runs an evolutionary algorithm first to see the shape of the front, then refines chosen points with a scalarized local solver.

## What we have learned

A scalarization folds several objectives into one, so that any single-objective solver can find one point per solve. The weighted sum is the simplest, but it reaches only the points on the lower-left boundary of the front's convex hull, which on ZDT2 are just the two ends. Even on a convex front it crowds its points where the front bends, and its answer for the beam depends on the units. The ε-constraint method reaches every Pareto-optimal point, and the beam's version is the engineer's own question. The augmented Tchebycheff function reaches nonconvex stretches with weights alone, and in the sweep it spread its eleven points most evenly.

Every one of these methods still needs one solve per point. A population can hold many trade-offs at once. The next article, [[nsga-ii|NSGA-II]], specifies the best-known way for an evolutionary algorithm to select within a population when fitness is a vector, so that one run approaches the whole front and spreads along it.

## References

- Boyd, S., and Vandenberghe, L. (2004). *Convex Optimization*. Cambridge University Press.
- Das, I., and Dennis, J. E. (1997). A closer look at drawbacks of minimizing weighted sums of objectives for Pareto set generation in multicriteria optimization problems. *Structural Optimization*, 14(1), 63–69.
- Das, I., and Dennis, J. E. (1998). Normal-boundary intersection: A new method for generating the Pareto surface in nonlinear multicriteria optimization problems. *SIAM Journal on Optimization*, 8(3), 631–657.
- Deb, K. (2001). *Multi-Objective Optimization Using Evolutionary Algorithms*. John Wiley & Sons.
- Eiben, A. E., and Smith, J. E. (2015). *Introduction to Evolutionary Computing*, 2nd ed., chapter 12. Springer.
- Haimes, Y. Y., Lasdon, L. S., and Wismer, D. A. (1971). On a bicriterion formulation of the problems of integrated system identification and system optimization. *IEEE Transactions on Systems, Man, and Cybernetics*, SMC-1(3), 296–297.
- Miettinen, K. (1999). *Nonlinear Multiobjective Optimization*. Kluwer Academic Publishers.
- Wierzbicki, A. P. (1980). The use of reference objectives in multiobjective optimization. In G. Fandel and T. Gal (Eds.), *Multiple Criteria Decision Making Theory and Application*, 468–486. Springer.
- Zhang, Q., and Li, H. (2007). MOEA/D: A multiobjective evolutionary algorithm based on decomposition. *IEEE Transactions on Evolutionary Computation*, 11(6), 712–731.
- Zitzler, E., Deb, K., and Thiele, L. (2000). Comparison of multiobjective evolutionary algorithms: Empirical results. *Evolutionary Computation*, 8(2), 173–195.
