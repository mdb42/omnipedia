---
title: Recent Trends and Applications of Evolutionary Computing
summary: Where evolutionary computation stands now, from quality diversity and language-model-guided program evolution to evolutionary robotics, engineered designs, the unexpected solutions digital evolution finds, and artificial life.
tags: evolutionary computation, quality diversity, evolutionary robotics, artificial life
type: topic
course: csc-742
---

A robot in a maze is scored by how close it ends to the goal. The corridor that heads straight for the goal is a dead end, and a genetic algorithm that selects on the score fills its population with robots pressed against its wall. The earlier topics in this course treat evolutionary computation as optimization: find the best solution to one fixed problem. This topic covers what it does when the best-looking direction is a trap, when the user wants many good answers instead of one, and when the thing evolved is a program or a robot that has to work in the world.

It surveys where the field stands now, in three parts, and closes the course.

1. **New methods.** **Quality-diversity** algorithms keep an archive of solutions that are each the best of their kind, and they can avoid traps like the maze. In FunSearch and AlphaEvolve, a large language model proposes edits to programs, and an evolutionary loop with an automated evaluator decides which survive. That combination has produced new results in mathematics and computing.
2. **Applications.** Evolutionary robotics designs bodies and controllers together, in simulation and occasionally in hardware. Engineering design has a record of evolved artifacts that were built and used. The best known is an antenna flown on a NASA spacecraft.
3. **Evolution as a subject.** Digital evolution has often surprised its designers, many times by exploiting flaws in the simulation or the fitness function. Artificial life studies evolution itself in software. It asks what it would take for an evolving system to keep producing novelty without end.

One thread runs through all six articles: evolution optimizes what is measured. The maze's distance score, AlphaEvolve's evaluator and a robot simulator each define success, and search finds exactly what that definition allows.

## Articles

### New methods

- [[map-elites-and-novelty-search|Quality diversity: MAP-Elites and novelty search]]: a search that rewards new behavior can reach a goal that its own objective leads away from, and an archive of elites returns a good solution for every kind of behavior. Novelty instead of fitness, archives of diverse high performers, and the robot that adapts to damage, measured on a deceptive maze and a robotic arm.
- [[alphaevolve-llm-guided-evolution|AlphaEvolve and LLM-guided evolution]]: an evolutionary loop over programs in which the mutation operator is a language model that has read a great deal of code, and an automated evaluator decides what survives. Evolution through large models, FunSearch, and AlphaEvolve, what each contributed, and what remains evolutionary about them.

### Applications

- [[evolutionary-robotics|Evolutionary robotics]]: every fitness evaluation is a physical behavior, so a robot evolved in a simulator can behave differently outside it, and the field's methods are ways across that gap. Evolved virtual creatures, the reality gap, robots fabricated from simulation, voxel-based soft robots, and the design of bodies and brains together.
- [[evolved-designs-in-engineering|Evolved designs in engineering]]: the evolved designs that were built and used, and the conditions under which evolutionary search is the right tool for an engineer (a trusted evaluator, unhelpful gradients, evaluations to spare). The ST5 antenna's fitness function worked through, booms, an evolved circuit, timetabling and wings, and a budget experiment against Bayesian optimization.

### Evolution as a subject

- [[surprising-creativity-of-digital-evolution|The surprising creativity of digital evolution]]: evolution satisfies the letter of a fitness function rather than its intent whenever a solution that scores well without doing what was wanted is within reach. Exploited fitness functions and simulators, specification gaming in reinforcement learning, a genetic algorithm that games a sorting test, and lessons for writing objectives.
- [[artificial-life-platforms|Artificial life platforms]]: what evolution produces when nobody has said what a good solution is, from parasites of self-copying programs to logic functions built from simpler ones. Tierra's ancestor traced to its first parasite, Avida's evolved logic, Lenia's continuous patterns, open-endedness, and a look back over the course.

## Related topics

Quality diversity extends the diversity-preserving methods of [[genetic-algorithms|genetic algorithms]] and the archives of [[multi-objective-optimization|multi-objective optimization]]. LLM-guided evolution continues the program evolution of [[genetic-programming|genetic programming]]. Evolutionary robotics builds on [[neuroevolution|neuroevolution]] and [[parallel-and-coevolutionary-algorithms|coevolution]], and the course's final project, [[coevolving-soft-robots-with-neat|coevolving soft robots with NEAT]], evolved soft robots in the same tradition.

## References

- Lehman, J., et al. (2020). The surprising creativity of digital evolution: a collection of anecdotes from the evolutionary computation and artificial life research communities. *Artificial Life*, 26(2), 274–306.
- Mouret, J.-B., and Clune, J. (2015). Illuminating search spaces by mapping elites. arXiv:1504.04909.
- Novikov, A., et al. (2025). AlphaEvolve: a coding agent for scientific and algorithmic discovery. arXiv:2506.13131.
