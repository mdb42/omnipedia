---
title: Evolution Strategies
summary: Evolutionary optimization of real-valued parameters by adapting the mutation distribution itself, from the (1+1)-ES and the 1/5 success rule to self-adaptation, CMA-ES, and natural evolution strategies.
tags: evolutionary computation, evolution strategies, continuous optimization, CMA-ES
type: topic
parent: evolutionary-computation
---

Minimize a sum of ten squares by adding Gaussian noise to the current point and keeping the result when it is no worse. With a step size of 0.01, the search makes good progress and then stalls: a step that was small far from the optimum is far too large near it. Make the bowl a million times more sharply curved in one direction than another, and no single step size suits both. This topic is about how a search sets the size, and then the shape, of its own mutations while it runs.

**Evolution strategies** are evolutionary algorithms that work directly on real-valued parameters, mutate them mainly with draws from a normal distribution, and adapt that distribution during the run. They began in Berlin in the 1960s, when Ingo Rechenberg and Hans-Paul Schwefel optimized the shapes of objects in flow experiments by random variation and selection ([[history-of-evolutionary-computation|history]]). Where [[genetic-algorithms|genetic algorithms]] grew out of models of adaptation and favored binary strings and crossover, evolution strategies asked how large each mutation should be. Steps that are too small make little progress, and steps that are too large miss improvements nearby, so the right step size changes as the search approaches an optimum.

The topic follows the field's answers in four steps.

1. Rechenberg's 1/5 success rule enlarges the step size when many mutations succeed and shrinks it when few do.
2. Schwefel let each individual carry its own step sizes and evolve them with the solution: self-adaptation.
3. Hansen and Ostermeier replaced that randomness with deterministic rules that learn the full covariance of the mutation distribution from the path the search has taken. The result, CMA-ES, is a standard method for difficult continuous problems.
4. Natural evolution strategies recast the approach as gradient ascent on the parameters of the search distribution, which connected it to machine learning and to reinforcement learning at scale.

The methods differ in what they adapt and in what tells them how to adapt it. In ten dimensions, on the ellipsoid with condition number $10^6$ used throughout the topic's experiments:

| Method | Mutation distribution adapted | Signal used | Ellipsoid, $n = 10$ |
|---|---|---|---|
| (1+1)-ES, 1/5 rule | one step size | success rate | not solved in $10^6$ evaluations |
| Self-adaptation, one step size | one step size per individual | selection of the individuals carrying it | not solved in $10^5$ |
| Self-adaptation, $n$ step sizes | axis-parallel ellipsoid | the same | about 11,600 evaluations, $(15/15,100)$ |
| CMA-ES | full covariance and step size | ranked steps and evolution paths | about 5,600 |
| SNES | axis-parallel ellipsoid | natural gradient of expected fitness | about 2,800 |

Rotate the ellipsoid so that its axes no longer match the coordinates, and CMA-ES needs about 5,500 evaluations, the same as before. SNES no longer reaches the target in $10^5$, and individual step sizes are tied to the coordinate axes in the same way. The sphere and this ellipsoid run through every article.

## Articles

- [[one-fifth-success-rule|The (1+1) ES and the 1/5 success rule]]: every fixed step size stalls on the sphere, because the useful range of step sizes shrinks with the distance to the optimum, and a rule that only counts successes keeps the search converging linearly. Rechenberg's progress-rate analysis and the evolution window, where 1/5 comes from, step-size control by success rate, and linear convergence.
- [[mu-lambda-selection-and-self-adaptation|Plus and comma selection and self-adaptation]]: selection, which only compares positions, also sorts the step sizes that produced them, and the article's experiments measure that pull under plus and comma selection. The $(\mu, \lambda)$ (mu, lambda) notation, recombination, self-adapted step sizes, why comma selection helps them, and cumulative step-size adaptation.
- [[cma-es|CMA-ES]]: a search that learns the shape of a rotated ellipsoid from nothing but the ranking of its samples. Weighted recombination, path-based step-size control, the rank-one and rank-μ covariance updates, the inverse Hessian, restarts, and a comparison with a binary genetic algorithm.
- [[natural-evolution-strategies|Natural evolution strategies and evolution strategies for reinforcement learning]]: the update derived from one principle, gradient ascent on expected fitness, which accounts approximately for the mean and rank-μ updates of CMA-ES and not for its evolution paths. Search gradients, the natural gradient, xNES and SNES, the link to CMA-ES, and evolution strategies for reinforcement learning at scale.

## Related topics

Evolution strategies share their history and vocabulary with the rest of [[evolutionary-computing-foundations|evolutionary computation]]. Their step-size control answers the local search trade-offs of [[local-search|hill climbing]]. They suit real-valued problems that [[genetic-algorithms|genetic algorithms]] handle through binary encodings, and weight-only [[neuroevolution|neuroevolution]] of large networks.

## What comes next

Every method in this topic optimizes one objective and returns one best point. The next topic, [[evolutionary-computing-frontiers|recent trends and applications]], takes up other goals, a whole repertoire of good and different solutions or a program written with the help of a language model, and begins with [[map-elites-and-novelty-search|MAP-Elites and novelty search]].

## References

- Beyer, H.-G., and Schwefel, H.-P. (2002). Evolution strategies: A comprehensive introduction. *Natural Computing*, 1(1), 3–52.
- Hansen, N. (2016). The CMA evolution strategy: A tutorial. arXiv:1604.00772.
