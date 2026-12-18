---
title: Parallel and Coevolutionary Algorithms
summary: Spreading an evolutionary algorithm across processors and subpopulations, and evolving populations whose fitness depends on one another, in competition or cooperation.
tags: evolutionary computation, parallel computing, coevolution
type: topic
parent: evolutionary-computation
---

A [[genetic-algorithms|genetic algorithm]] with 64 individuals spends 20 milliseconds evaluating each one, so a generation takes about 1.3 seconds, nearly all of it waiting for fitness values. Those evaluations are independent, and a machine with 8 cores could run eight at once. Splitting a population of 240 into 8 islands that trade two members every few generations does something more surprising. On Rastrigin's function it found the optimum in 29 of 30 runs, where one undivided population never did. And some problems have no fixed fitness function at all, only opponents. This topic follows what happens to an evolutionary algorithm when its population is spread across processors, divided into groups, or scored against other populations that are evolving too. Spreading the evaluations changes only the speed. Dividing the population changes the search. Scoring against evolving populations makes fitness relative, so that progress has to be measured in another way.

Two ideas share this topic because both change what a population is. **Parallel evolutionary algorithms** spread the work, or the population itself, across processors. **Coevolution** makes an individual's fitness depend on other evolving individuals rather than on a fixed function.

The topic runs in five steps.

1. Parallel evaluation: a master farms out fitness evaluations to workers without changing the algorithm at all.
2. Islands: dividing the population changes the algorithm's behavior, often for the better, probably because the islands explore different regions before migration mixes their discoveries.
3. Competition: solutions are scored against opponents that are themselves improving, as when sorting networks were evolved against populations of hard test cases, or game strategies against each other.
4. Cooperation: a problem is split into parts, each evolved by its own population and scored by how well it works with the others.
5. Measuring progress: when fitness is relative, a population can run hard and stay in place, cycle through strategies without improving, or lose the gradient entirely. Biology calls the first situation the Red Queen effect, after the Red Queen's race in *Through the Looking-Glass*, and measuring real progress under those conditions takes its own methods.

Both forms of coevolution can find solutions that a fixed fitness function would not have rewarded, and both bring problems of their own.

## Articles

### Parallel evolution

- [[master-slave-parallel-evaluation|Master-slave parallel evaluation]]: farming the evaluations out to workers speeds an evolutionary algorithm up without changing it. In Cantú-Paz's model the time per generation is lowest at a processor count equal to the square root of the population size times the ratio of evaluation to communication time. The best speedup is half that count, and workers beyond it slow the algorithm down, because each one adds more communication than it saves evaluation. Parallel implementation against parallel model, synchronous and asynchronous schemes, Cantú-Paz's model of the optimal number of workers and Amdahl's law, checked on a multi-core desktop, and the cost of uneven evaluation times.
- [[island-model-genetic-algorithms|Island model genetic algorithms]]: dividing a population, so that each individual competes with fewer others, changes the search. In the article's experiment, eight islands of 30 that exchanged migrants found the optimum of Rastrigin's function far more often than one population of 240. The article's explanation, which the experiment supports but does not test directly, is that the islands settle on different partial solutions and migration brings them together for crossover to combine. Migration rate, interval and topology, takeover time predicted from a topology's diameter, the early experiments, cellular evolutionary algorithms, and a comparison with one population on two test functions.

### Coevolution

- [[competitive-coevolution|Competitive coevolution]]: tests or opponents that evolve along with the solutions stay pitched at the solutions' level, but the resulting scores are relative and do not show by themselves whether either side is improving. Relative fitness, Hillis's host-parasite sorting networks, Axelrod's prisoner's dilemma, fitness sharing, shared sampling and the hall of fame, and an experiment in which relative and absolute progress come apart.
- [[cooperative-coevolution|Cooperative coevolution]]: splitting a problem among populations that are scored together pays off when the parts interact weakly. An algorithm that solves Rastrigin's function fails once the function is rotated, because each population can move only along its own coordinate axis. Potter and De Jong's architecture, separability, relative overgeneralization in the climbing game, grouping variables for large-scale optimization, and the link to neuroevolution.
- [[red-queen-dynamics|Red Queen dynamics in coevolution]]: a flat fitness curve in a coevolutionary run can hide progress, a cycle or a standstill, and only comparisons with fixed opponents from the past tell them apart. Van Valen's hypothesis, Lotka-Volterra cycles as an analogy, the named pathologies seen in experiments with one and two populations, CIAO plots and master and dominance tournaments, and Pareto coevolution and archives.

## Related topics

Island models are one of the diversity-preserving methods discussed with [[selection-pressure-and-premature-convergence|selection pressure]] in genetic algorithms. Cooperative coevolution is the principle behind the subpopulation methods of [[neuroevolution|neuroevolution]], and the course's final project coevolved robot bodies with their controllers. Pareto coevolution borrows its comparisons from [[multi-objective-optimization|multi-objective optimization]].

## What comes next

The algorithms in this topic use variation operators fixed in advance. In the next topic, [[evolution-strategies|evolution strategies]], the algorithm tunes its own mutation, adapting the size and shape of its steps to the problem as it goes. It begins with [[one-fifth-success-rule|the (1+1) ES and the 1/5 success rule]].

## References

- Cantú-Paz, E. (2000). *Efficient and Accurate Parallel Genetic Algorithms*. Kluwer.
- Popovici, E., Bucci, A., Wiegand, R. P., and de Jong, E. D. (2012). Coevolutionary principles. In G. Rozenberg, T. Bäck, and J. N. Kok (eds.), *Handbook of Natural Computing*, 987–1033. Springer.
