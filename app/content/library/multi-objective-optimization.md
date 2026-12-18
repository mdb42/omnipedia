---
title: Multi-Objective Optimization
summary: Optimizing several conflicting objectives at once, from Pareto dominance and scalarization to NSGA-II and its successors, and the indicators used to judge the fronts they find.
tags: evolutionary computation, optimization, multi-objective optimization, Pareto optimality
type: topic
parent: evolutionary-computation
---

A steel beam clamped to a wall should be light and stiff. A beam 20 mm thick and 200 mm long weighs 0.49 kg and deflects 1.64 mm under its load. One 30 mm thick weighs 1.10 kg and deflects only 0.32 mm. Neither is better, and no fitness value can rank them until someone says how much a kilogram is worth in millimeters. What should an optimizer return when the objectives conflict?

The answer is a set of trade-offs, and this topic shows how a population of candidates can find it. A solution is [[pareto-dominance|Pareto optimal]] when no other solution is at least as good in every objective and better in one. The image of the Pareto-optimal set in objective space is the Pareto front. **Multi-objective optimization** is the problem of finding that front, or a useful approximation of it, so that a decision maker can choose among the trade-offs knowing what each one costs.

Classical methods solve a sequence of single-objective problems, for example weighted sums of the objectives with different weights. Evolutionary algorithms offer a different route. A population can hold many trade-offs at once, so one run can approximate a whole front. This idea was tried in the mid-1980s. It became practical in the 1990s, once selection was based on Pareto dominance and populations were kept spread along the front. NSGA-II, published in 2002, combined fast non-dominated sorting, a crowding measure and elitism, and became one of the most widely used algorithms in the field. Comparing algorithms then raised a problem of its own. A front is a set of points, not a number, and the indicators that reduce it to a number can disagree.

The topic runs in three steps:

- the concepts: dominance and the front, and the classical ways of reducing several objectives to one;
- the algorithms: NSGA-II in full, then the family of evolutionary methods around it;
- measuring results: indicators of front quality, and a paper from the course that ranks optimizers by Pareto optimality.

Three examples run through the unit. Deb's **cantilever beam**, whose front is known in closed form, carries the concepts. **ZDT1 and ZDT2**, standard test problems with a convex and a nonconvex front, show where weighted sums fail and how NSGA-II performs. **Nine designs** on two objectives are small enough to sort and crowd by hand.

## Articles

### Concepts

- [[pareto-dominance|Pareto dominance and Pareto optimality]]: defines what "best" means when no single number ranks the candidates. Dominance, the Pareto-optimal set and front, ideal and nadir points, and local fronts, worked through on the cantilever beam, whose front is found in closed form.
- [[weighted-sum-and-epsilon-constraint|Weighted sums and the ε-constraint method]]: shows that adding the objectives with weights reaches only the two ends of the nonconvex ZDT2 front, and that bounds on one objective or a Tchebycheff function reach the points between. The convex-hull argument, the ε-constraint and Tchebycheff methods, and a sweep of all three on ZDT1 and ZDT2.

### Algorithms

- [[nsga-ii|NSGA-II]]: specifies how a genetic algorithm chooses survivors when fitness is a vector. Fast non-dominated sorting, crowding distance and elitist survivor selection on the nine designs, and a 30-seed reproduction on ZDT1 to ZDT3 in which one unstated operator detail decides the outcome.
- [[multi-objective-evolutionary-algorithms|Multi-objective evolutionary algorithms]]: shows that other algorithms do not keep the same designs as NSGA-II. Asked to discard one of five non-dominated designs, NSGA-II discards C and IBEA discards A. From VEGA and MOGA through SPEA2, MOEA/D and indicator-based selection to NSGA-III, with each algorithm's choices computed on the nine designs, three of them run on ZDT1 and ZDT2, and a count of how dominance loses its grip as objectives are added.

### Measuring results

- [[hypervolume-and-generational-distance|Quality indicators for Pareto fronts]]: establishes what a number can say when two optimizers return different fronts. A larger hypervolume shows that a front is not worse than another, and no finite set of such numbers can always show that it is better. Hypervolume, generational distance, IGD and IGD+, spacing, spread and the ε-indicator on four constructed fronts, how the reference point can reverse a hypervolume ranking, and what no unary indicator can prove.
- [[pareto-optimal-ranking-of-optimizers|Ranking multi-objective optimizers with Pareto optimality]]: describes a way to combine many indicators into one ranking without weights, and shows that the choice of indicators then acts as the weights. The paper presented in the course, which sorts runs into Pareto levels by their indicator scores, its four ranking rules on the CEC 2018 competition, and an example in which one indicator decides the outcome.

## Related topics

Multi-objective algorithms reuse the encodings, operators, and selection schemes of [[genetic-algorithms|genetic algorithms]], replacing a single fitness value with dominance and diversity measures. Constraints are often handled with the same feasibility rules described in [[constraint-handling-in-evolutionary-algorithms|constraint handling]]. In [[neuroevolution|neuroevolution]] and [[evolutionary-computing-frontiers|quality diversity]], keeping a spread of solutions rather than one winner reappears in other forms.

## What comes next

The algorithms in this topic search over vectors of fixed length. The next topic, [[genetic-programming|genetic programming]], evolves programs, whose size and shape are not known in advance. It begins with [[program-trees-in-genetic-programming|program trees]].

## References

- Deb, K. (2001). *Multi-Objective Optimization Using Evolutionary Algorithms*. John Wiley & Sons.
- Deb, K., Pratap, A., Agarwal, S., and Meyarivan, T. (2002). A fast and elitist multiobjective genetic algorithm: NSGA-II. *IEEE Transactions on Evolutionary Computation*, 6(2), 182–197.
- Eiben, A. E., and Smith, J. E. (2015). *Introduction to Evolutionary Computing*, 2nd ed. Springer.
- Miettinen, K. (1999). *Nonlinear Multiobjective Optimization*. Kluwer Academic Publishers.
