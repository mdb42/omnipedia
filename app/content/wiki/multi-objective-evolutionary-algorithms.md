---
title: Multi-Objective Evolutionary Algorithms
summary: How evolutionary algorithms came to optimize several objectives at once, from VEGA to NSGA-III. Pareto ranking and fitness sharing, elitist archives (SPEA, SPEA2, PAES), decomposition (MOEA/D), indicator-based selection (IBEA, SMS-EMOA), and why many objectives need reference points, with a computed demonstration of how dominance loses its grip as objectives are added.
tags: evolutionary computation, multi-objective optimization, Pareto dominance, survey
topic: multi-objective-optimization
---

A single-objective [[what-is-evolutionary-computation|evolutionary algorithm]] needs one number per individual: its fitness. Selection compares those numbers, and the population moves toward the best. With two or more conflicting objectives, say cost and weight of a bracket, each individual has a vector instead, and two vectors often cannot be ordered. A light, expensive bracket and a heavy, cheap one are both reasonable answers. The goal is no longer a single optimum but the whole set of [[pareto-dominance|Pareto-optimal]] trade-offs, so that a designer can choose among them afterwards.

A population is well suited to this goal, since it can hold many trade-offs at once and find them in one run, instead of the one-at-a-time solutions of [[weighted-sum-and-epsilon-constraint|weighted sums and ε-constraints]]. What it needs is a way to turn objective vectors into selection decisions. Every multi-objective evolutionary algorithm (MOEA) answers three questions:

- **Fitness assignment.** How are vectors turned into a preference between individuals? This determines whether the population moves toward the Pareto front, the convergence goal.
- **Diversity.** What keeps the population spread along the front rather than collapsed onto one part of it? This is the spread goal.
- **Elitism.** Are good non-dominated solutions protected from being lost by chance?

The history of the field, surveyed in Eiben and Smith (2015, ch. 12), is largely a sequence of better answers to these three questions. This article follows that sequence. The most widely used of these algorithms, [[nsga-ii|NSGA-II]], has its own article with a full specification and an experiment.

## Selecting one objective at a time: VEGA

The usual starting point of the history is Schaffer's **vector evaluated genetic algorithm** (VEGA), presented in 1985. VEGA changes only selection. With $q$ objectives and population size $N$, it fills $q$ subpopulations of size $N/q$, each by fitness-proportional selection on one objective alone, shuffles them together, and then applies crossover and mutation as usual (Schaffer, 1985; Fonseca and Fleming, 1993).

The weakness is that no individual is ever selected for being a good compromise. Fonseca and Fleming (1993) pointed out, after Richardson and colleagues, that shuffling the subpopulations together is equivalent to selecting on a weighted sum of the objectives, with weights that depend on the current population. Two non-dominated individuals are then generally sampled at different rates, and on some shapes of front the population tends to split into groups that each excel in one objective, which Schaffer had anticipated and called speciation. Horn, Nafpliotis and Goldberg (1994) summarized the experience: VEGA seems able to find only the extreme points of the front.

## Pareto ranking with niching: MOGA, NPGA and NSGA

In his review of VEGA, Goldberg (1989) proposed the idea that shaped the next generation of algorithms: rank individuals by non-domination, so that selection depends only on Pareto dominance and not on any weighting, and add a niching method to keep the population from converging to a single point of the front. Three algorithms of 1993 and 1994 implemented the proposal in different ways. All three used [[selection-pressure-and-premature-convergence|fitness sharing]] or a relative of it, which divides an individual's fitness by a niche count of the neighbours within a radius $\sigma_{\text{share}}$.

**MOGA** (Fonseca and Fleming, 1993) gives each individual the rank

$$\text{rank}(x) = 1 + p(x),$$

where $p(x)$ is the number of individuals in the current population that dominate $x$. Non-dominated individuals have rank 1. Fitness is assigned by interpolating from the best rank to the worst, usually linearly, and then averaging the fitness of individuals that share a rank, so that all of them are sampled at the same rate. Sharing is applied in objective space, and the niche counts scale fitness within each rank, which spreads the population along the trade-off surface rather than across the decision variables.

**NPGA**, the niched Pareto genetic algorithm (Horn, Nafpliotis and Goldberg, 1994), replaces ranking with **Pareto domination tournaments**. Two candidates are drawn, together with a comparison set of $t_{\text{dom}}$ individuals. If one candidate is dominated by some member of the comparison set and the other is not, the other wins. Otherwise the tournament is a tie, and the candidate with the smaller niche count wins. $t_{\text{dom}}$ controls the domination pressure. On Schaffer's single-variable test problem, with $N = 30$, $t_{\text{dom}} = 4$ and $\sigma_{\text{share}} = 0.1$, NPGA maintained a fairly even spread of solutions along the front, stable for 200 generations.

**NSGA**, the non-dominated sorting genetic algorithm (Srinivas and Deb, 1994), sorts the population into fronts. The non-dominated individuals form the first front and all receive the same dummy fitness. Sharing on the decision vectors degrades that fitness within the front. The front is then set aside, the next non-dominated set is extracted and given a dummy fitness smaller than the smallest shared fitness of the front before, and so on until every individual is classified. The original study combined this with stochastic remainder selection (Zitzler and Thiele, 1999, summarize the procedure).

These algorithms established Pareto ranking as the basis of fitness. Deb, Pratap, Agarwal and Meyarivan (2002) later named the three criticisms that NSGA had attracted, which apply to this whole generation: sorting that cost $O(MN^3)$ per generation for $M$ objectives and $N$ individuals, the lack of elitism, and the need to choose $\sigma_{\text{share}}$.

## Elitism and archives: SPEA, PAES and SPEA2

A non-elitist algorithm can find a Pareto-optimal solution and lose it in the next generation. Zitzler, Deb and Thiele (2000) compared several algorithms on six test problems, now known as the ZDT problems, and concluded that elitism is an important factor in improving multi-objective search. The elitist algorithms of this period keep the best solutions found so far, either in a separate archive or by selecting survivors from parents and offspring together.

**SPEA**, the strength Pareto evolutionary algorithm (Zitzler and Thiele, 1999), keeps an **external archive** $P'$ of the non-dominated solutions found so far. Each archive member $i$ receives a **strength**

$$s_i = \frac{n_i}{N + 1},$$

where $n_i$ is the number of members of the population (of size $N$) that it covers, that is, dominates or equals. A population member $j$ receives the fitness

$$f_j = 1 + \sum_{i \in P',\ i \text{ covers } j} s_i,$$

to be minimized, and an archive member's fitness is its strength. Every archive member therefore has fitness below 1 and every population member at least 1. The scheme is also a niching method without a radius: an archive member that covers many population members has a high strength, which penalizes all of them, so individuals in crowded regions of the front are selected less often. Parents are chosen by binary tournaments from the population and archive together. When the archive grows beyond its maximum size, it is reduced by average-linkage clustering, the agglomerative method of [[hierarchical-clustering|hierarchical clustering]], keeping one representative per cluster.

**PAES**, the Pareto archived evolution strategy (Knowles and Corne, 2000), is elitism in its simplest form: a single parent, a single mutant, and an archive. In the version Deb et al. (2002) summarize, a mutant that dominates its parent replaces it, and a dominated mutant is discarded, as in a [[hill-climbing|hill climber]]. When neither dominates the other, the archive decides: a mutant that dominates archive members is accepted, and otherwise the less crowded of parent and mutant is preferred. Crowding is measured on a grid that divides objective space into cells and adapts to the archive's range.

**SPEA2** (Zitzler, Laumanns and Thiele, 2001) revised SPEA in three ways. Fitness is finer grained: the strength $S(i)$ of every individual, in the population and archive together, is the number of individuals it dominates, and its raw fitness $R(i)$ is the sum of the strengths of the individuals that dominate it. Non-dominated individuals have $R(i) = 0$. A density term breaks ties among equal raw fitness:

$$D(i) = \frac{1}{\sigma_i^k + 2}, \qquad F(i) = R(i) + D(i),$$

where $\sigma_i^k$ is the distance in objective space to the $k$-th nearest neighbour, with $k$ the square root of the combined population and archive size. The 2 in the denominator keeps $D(i)$ below 1, so it never outweighs a difference in raw fitness. The archive has a fixed size: if there are too few non-dominated individuals it is filled with the best dominated ones, and if there are too many it is truncated by repeatedly removing the individual closest to its nearest neighbour, with ties broken by the second-nearest distance and so on.

**NSGA-II** belongs to the same period. It answers the three criticisms of NSGA with a fast sorting procedure, the crowding distance in place of sharing, and survivor selection from parents and offspring combined. Its specification is in [[nsga-ii|the NSGA-II article]].

## Decomposition: MOEA/D

The Pareto-based algorithms never scalarize the objectives. Zhang and Li (2007) took the opposite route and returned to classical scalarization, but solved many scalar problems at once. **MOEA/D**, the multi-objective evolutionary algorithm based on decomposition, starts from $N$ evenly spread weight vectors $\lambda^1, \dots, \lambda^N$, each defining a scalar subproblem. With the **Tchebycheff** approach, in minimization form, subproblem $j$ is

$$\min_x \; g^{te}(x \mid \lambda^j, z^*) = \max_{1 \le i \le M} \lambda^j_i \, \lvert f_i(x) - z^*_i \rvert,$$

where $z^*$ is the reference point of the best value seen for each objective. Unlike a weighted sum, which cannot reach points on non-convex parts of a front (see [[weighted-sum-and-epsilon-constraint|the weighted-sum article]]), every Pareto-optimal point is the optimum of some Tchebycheff subproblem. The paper also proposes a penalty-based boundary intersection (PBI) approach, which measures a point's distance along the direction of a weight vector and adds a penalty, controlled by a parameter $\theta$, for its distance from that direction.

The population holds one solution per subproblem, the best found so far. Each subproblem has a **neighbourhood**, the $T$ subproblems with the closest weight vectors, and the algorithm exploits the expectation that neighbouring subproblems have similar optima. In each generation, for each subproblem $j$:

1. Pick two subproblems from the neighbourhood of $j$ at random and create a child $y$ from their current solutions.
2. Update $z^*$ with $y$'s objective values.
3. For each neighbour $k$ of $j$, replace $k$'s solution with $y$ if $y$ is at least as good for subproblem $k$.
4. Add $y$ to an external archive of non-dominated solutions if no member dominates it, removing the members it dominates.

Diversity comes from the spread of the weight vectors rather than from a density estimate, and mating is restricted to neighbours. $T$ trades exploration against exploitation: too small, and parents are nearly identical; too large, and parents from distant subproblems produce children that are poor for the subproblem at hand. Zhang and Li reported that MOEA/D had a lower computational cost per generation than NSGA-II and performed better than or similarly to it and to the earlier MOGLS on multi-objective knapsack problems and continuous test problems.

## Indicators as fitness: IBEA and SMS-EMOA

Every algorithm above pursues convergence and spread through separate mechanisms, and so each pursues an implicit and slightly different notion of a good front. Zitzler and Künzli (2004) proposed to state the goal explicitly as a **quality indicator** and select on it directly. Their **IBEA** (indicator-based evolutionary algorithm) uses a binary indicator $I(A, B)$ comparing two sets. The main example is the **additive ε-indicator**, the smallest amount by which every objective of $A$ must be shifted for $A$ to weakly dominate $B$:

$$I_{\varepsilon+}(A, B) = \min_{\varepsilon} \left\{ \forall x_2 \in B \;\, \exists x_1 \in A : f_i(x_1) - \varepsilon \le f_i(x_2) \text{ for } i = 1, \dots, n \right\}.$$

Each individual's fitness sums the indicator values of all others against it,

$$F(x_1) = \sum_{x_2 \in P \setminus \{x_1\}} -e^{-I(\{x_2\}, \{x_1\}) / \kappa},$$

to be maximized, where $\kappa > 0$ is a scaling factor. The exponential amplifies the influence of individuals that dominate $x_1$ over those that do not. Environmental selection removes the individual with the smallest fitness, updates the fitness of the rest, and repeats until the population is back to size. No separate diversity mechanism is needed. In the adaptive version, which scales the indicator values by their maximum absolute value, $\kappa = 0.05$ was used for all problems. The paper also defines a hypervolume-based indicator for the same scheme.

**SMS-EMOA** (Beume, Naujoks and Emmerich, 2007) selects on the **hypervolume**, the region of objective space that a set dominates, bounded by a reference point (see [[hypervolume-and-generational-distance|quality indicators for Pareto fronts]]). It is a steady-state $(\mu + 1)$ algorithm: each step creates one offspring, sorts the $\mu + 1$ individuals into non-dominated fronts as NSGA-II does, and discards the member of the worst front that contributes least hypervolume, the volume that would be lost if it were removed. The journal paper also develops a selection criterion based on the number of solutions that dominate each point. Hypervolume rewards convergence and spread in a single number, but it depends on the choice of reference point, and its cost grows quickly with the number of objectives, which limits hypervolume-based selection to problems with a few objectives.

## Many objectives and NSGA-III

Problems with four or more objectives are called **many-objective** (Deb and Jain, 2014), and the Pareto-based algorithms struggle with them. Deb and Jain list three difficulties. A large fraction of a population becomes non-dominated, which leaves Pareto ranking with little to choose between. Diversity measures become expensive to compute in high dimensions. And fronts become hard to visualize and to evaluate, since indicators such as the hypervolume grow expensive or uninformative.

The first difficulty is easy to quantify. The script `tools/experiments/evolution/many_objective.py` in the site repository draws 100 points uniformly at random from the unit hypercube, 30 times for each number of objectives $M$, and counts the non-dominated points, those that non-dominated sorting would place in the first front:

| Objectives $M$ | Non-dominated fraction, median (IQR) | Mean number of fronts |
|---|---|---|
| 2 | 0.05 (0.04 to 0.06) | 16.6 |
| 3 | 0.15 (0.12 to 0.17) | 7.8 |
| 5 | 0.43 (0.41 to 0.52) | 3.9 |
| 10 | 0.94 (0.92 to 0.95) | 2.0 |
| 15 | 1.00 (1.00 to 1.00) | 1.2 |

The simulated means agree with the exact expectation for independent continuous objectives, computed by the script from a short recursion: 0.052, 0.143, 0.439, 0.938 and 0.997. With ten objectives, random points are almost all mutually non-dominated, and an algorithm that prefers non-dominated individuals exerts almost no pressure toward the front. Ishibuchi, Tsukamoto and Nojima (2008) review this and the remedies proposed for it. Random points are the extreme case, since correlated objectives behave like fewer objectives, but the trend is general.

**NSGA-III** (Deb and Jain, 2014) keeps the NSGA-II framework and replaces the crowding distance, which is the part that fails in many dimensions. The algorithm places $H$ **reference points** on the unit simplex, the hyperplane on which the normalized objectives sum to 1, by the systematic method of Das and Dennis (1998). With $p$ divisions along each objective, the reference points are all vectors whose coordinates are non-negative multiples of $1/p$ summing to 1, and there are

$$H = \binom{M + p - 1}{p}$$

of them. For $M = 3$ and $p = 12$, $H = \binom{14}{12} = 91$; for $M = 5$ and $p = 6$, $H = 210$. The script enumerates these sets and confirms both counts. It also shows a limitation that Deb and Jain point out: when $p < M$, no reference point lies strictly inside the simplex. All 220 points for $M = 10$ and $p = 3$ have at least one zero coordinate, so for eight or more objectives the paper used two layers of points, a boundary layer and an inner layer.

Survivor selection proceeds as in NSGA-II until the last front $F_l$ that does not fit. Then:

1. **Normalize.** Subtract the ideal point, the minimum of each objective over the candidates. Find an extreme point for each objective by minimizing an achievement scalarizing function, pass a hyperplane through the $M$ extreme points, and divide each objective by the hyperplane's intercept on its axis.
2. **Associate.** Join each reference point to the origin to form a reference line, and associate each candidate with the line nearest to it in perpendicular distance.
3. **Count niches.** For each reference point $j$, the niche count $\rho_j$ is the number of already selected members (those from the fronts before $F_l$) associated with it.
4. **Fill.** Repeatedly take a reference point with the smallest $\rho_j$, breaking ties at random. If $\rho_j = 0$ and some member of $F_l$ is associated with it, add the one closest to its reference line; if $\rho_j \ge 1$, add a random associated member of $F_l$. Increment $\rho_j$. A reference point with no associated member in $F_l$ is excluded for the rest of the generation.

Because selection already favours sparsely populated reference directions, NSGA-III uses no tournament: parents are picked at random from the survivors. The population size is set to the smallest multiple of four greater than $H$, for example 92 for $H = 91$. Deb and Jain compared NSGA-III with two versions of MOEA/D on test problems with three to fifteen objectives, measured by the inverted generational distance to the targeted points on the front. A companion paper extended the method to constrained problems (Jain and Deb, 2014).

## The lineage in one table

| Algorithm | Year | How objectives drive selection | Diversity | Elitism |
|---|---|---|---|---|
| VEGA | 1985 | One objective per subpopulation | None | No |
| MOGA | 1993 | Rank = 1 + number of dominators | Sharing in objective space | No |
| NPGA | 1994 | Domination tournaments against a sample | Niche count breaks ties | No |
| NSGA | 1994 | Non-dominated fronts, dummy fitness | Sharing within each front | No |
| SPEA | 1999 | Strength of covering archive members | Strength niching, clustering | Archive |
| PAES | 2000 | Dominance against parent and archive | Adaptive grid | Archive |
| SPEA2 | 2001 | Raw fitness from strengths | $k$-th nearest neighbour, truncation | Fixed archive |
| NSGA-II | 2002 | Non-dominated sorting | Crowding distance | Parents and offspring |
| IBEA | 2004 | Pairwise indicator values | Implicit in the indicator | Parents and offspring |
| MOEA/D | 2007 | Scalar subproblems | Spread of weight vectors | Best per subproblem |
| SMS-EMOA | 2007 | Non-dominated sorting, hypervolume | Hypervolume contribution | Steady state |
| NSGA-III | 2014 | Non-dominated sorting, reference points | Niche counts per reference line | Parents and offspring |

The years are those of the publications cited here. PAES first appeared at a 1999 conference.

## Limits and open questions

Comparing these algorithms is itself a multi-objective problem. A result is a set of points, and a single number can only summarize it by adopting a preference: the hypervolume prefers some shapes of front and depends on its reference point, and distance-based measures need the true front. Rankings of algorithms can change with the indicator, as [[pareto-optimal-ranking-of-optimizers|Pareto-optimal ranking of optimizers]] discusses. The [[no-free-lunch-theorems|no free lunch theorems]] add that no algorithm is best across all problems. The tables in the papers above are evidence about particular test problems, budgets and parameter settings, and an algorithm that leads on the ZDT problems may trail on rotated or many-objective ones.

## References

- Beume, N., Naujoks, B., and Emmerich, M. (2007). SMS-EMOA: Multiobjective selection based on dominated hypervolume. *European Journal of Operational Research*, 181(3), 1653–1669.
- Das, I., and Dennis, J. E. (1998). Normal-boundary intersection: A new method for generating the Pareto surface in nonlinear multicriteria optimization problems. *SIAM Journal on Optimization*, 8(3), 631–657.
- Deb, K., and Jain, H. (2014). An evolutionary many-objective optimization algorithm using reference-point-based nondominated sorting approach, Part I: Solving problems with box constraints. *IEEE Transactions on Evolutionary Computation*, 18(4), 577–601.
- Deb, K., Pratap, A., Agarwal, S., and Meyarivan, T. (2002). A fast and elitist multiobjective genetic algorithm: NSGA-II. *IEEE Transactions on Evolutionary Computation*, 6(2), 182–197.
- Eiben, A. E., and Smith, J. E. (2015). *Introduction to Evolutionary Computing*, 2nd ed., chapter 12. Springer.
- Fonseca, C. M., and Fleming, P. J. (1993). Genetic algorithms for multiobjective optimization: Formulation, discussion and generalization. In *Proceedings of the Fifth International Conference on Genetic Algorithms*, 416–423. Morgan Kaufmann.
- Goldberg, D. E. (1989). *Genetic Algorithms in Search, Optimization, and Machine Learning*. Addison-Wesley.
- Horn, J., Nafpliotis, N., and Goldberg, D. E. (1994). A niched Pareto genetic algorithm for multiobjective optimization. In *Proceedings of the First IEEE Conference on Evolutionary Computation*, 82–87. IEEE.
- Ishibuchi, H., Tsukamoto, N., and Nojima, Y. (2008). Evolutionary many-objective optimization: A short review. In *Proceedings of the 2008 IEEE Congress on Evolutionary Computation*, 2419–2426. IEEE.
- Jain, H., and Deb, K. (2014). An evolutionary many-objective optimization algorithm using reference-point based nondominated sorting approach, Part II: Handling constraints and extending to an adaptive approach. *IEEE Transactions on Evolutionary Computation*, 18(4), 602–622.
- Knowles, J. D., and Corne, D. W. (2000). Approximating the nondominated front using the Pareto archived evolution strategy. *Evolutionary Computation*, 8(2), 149–172.
- Schaffer, J. D. (1985). Multiple objective optimization with vector evaluated genetic algorithms. In *Proceedings of the First International Conference on Genetic Algorithms and Their Applications*, 93–100. Lawrence Erlbaum.
- Srinivas, N., and Deb, K. (1994). Multiobjective optimization using nondominated sorting in genetic algorithms. *Evolutionary Computation*, 2(3), 221–248.
- Zhang, Q., and Li, H. (2007). MOEA/D: A multiobjective evolutionary algorithm based on decomposition. *IEEE Transactions on Evolutionary Computation*, 11(6), 712–731.
- Zitzler, E., Deb, K., and Thiele, L. (2000). Comparison of multiobjective evolutionary algorithms: Empirical results. *Evolutionary Computation*, 8(2), 173–195.
- Zitzler, E., and Künzli, S. (2004). Indicator-based selection in multiobjective search. In *Parallel Problem Solving from Nature, PPSN VIII*, Lecture Notes in Computer Science 3242, 832–842. Springer.
- Zitzler, E., Laumanns, M., and Thiele, L. (2001). *SPEA2: Improving the Strength Pareto Evolutionary Algorithm*. TIK-Report 103, Computer Engineering and Networks Laboratory (TIK), ETH Zurich.
- Zitzler, E., and Thiele, L. (1999). Multiobjective evolutionary algorithms: A comparative case study and the strength Pareto approach. *IEEE Transactions on Evolutionary Computation*, 3(4), 257–271.
