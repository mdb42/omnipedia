---
title: Neuroevolution
summary: Evolving neural networks, from fixed-topology weight evolution to NEAT's growing topologies, speciation, CPPNs and HyperNEAT, and evolutionary architecture search, with a soft-robot project from the course.
tags: evolutionary computation, neuroevolution, neural networks, NEAT
type: topic
course: csc-742
---

XOR is the classic problem a neural network cannot solve without a hidden unit. Given a network with two hidden units, a genetic algorithm finds weights for XOR after a median of 840 evaluations. Asked to start with no hidden units and discover that one is needed, it faces a different problem. Can evolution design the network itself, its structure as well as its weights, when the only feedback is a score?

**Neuroevolution** uses evolutionary algorithms to design neural networks. In its simplest form, the structure is fixed and evolution searches only the weights. That needs no gradient, so it works when the only feedback is a score at the end of an episode, as in many control and game-playing tasks.

More ambitious methods evolve the structure as well: which neurons exist, how they connect, and what each computes. That raises two problems a bit-string genetic algorithm never meets:

- Two networks can compute the same function with their hidden units in different orders, so crossing them can produce nonsense.
- New structure usually performs worse at first, before its weights are tuned, so selection tends to remove it before it can prove useful.

NeuroEvolution of Augmenting Topologies (NEAT), published by Kenneth Stanley and Risto Miikkulainen in 2002, answered both. It marks every new gene with a historical innovation number, so that crossover can line up matching parts of different networks. It divides the population into species, so that new structure competes mainly within its own niche. And it starts from minimal networks and adds structure by mutation, so that networks grow only as far as selection rewards.

The topic runs in four steps:

1. weights alone: a fixed network, and what goes wrong when two good networks are crossed;
2. structure: NEAT's genome, its markings and its species;
3. scale: CPPNs and HyperNEAT, which encode a large network as a function of the geometry of its neurons, and evolutionary search for deep image-recognition architectures;
4. the course's final project, NEAT evolving the bodies and controllers of simulated soft robots.

XOR runs through the first three articles, with one fitness, $(4 - \sum \lvert \text{error} \rvert)^2$, so a hand-built network, a from-scratch NEAT and its speciation experiments can be compared directly. All of them meet the same fitness trap at 9.

## Articles

### Evolving networks

- [[fixed-topology-neuroevolution|Evolving neural network weights]]: if a person fixes the network, can evolution find its weights, and what goes wrong when two good networks are crossed? A seeded genetic algorithm on XOR against mutation alone and random search, competing conventions, SANE and ESP, and where evolution competes with gradient-based training.
- [[neat-augmenting-topologies|NEAT: NeuroEvolution of Augmenting Topologies]]: how can networks of different shapes be crossed, and how can new structure survive long enough to be tuned? Historical markings, crossover worked by hand, complexification, and the paper's results beside a reimplementation over 100 seeds.
- [[speciation-in-neat|Speciation in NEAT]]: how does NEAT decide which networks compete with which, and what happens without it? The compatibility distance, fitness sharing, stagnation, dynamic thresholds, and XOR with speciation switched off.

### Indirect encodings and architecture search

- [[cppns-and-hyperneat|CPPNs and HyperNEAT]]: can a small evolved network state a rule once and expand it into the connections of a much larger one? Pattern-producing networks and the regularities they produce, HyperNEAT's substrates with one CPPN queried at five resolutions, and what a bias toward regularity costs.
- [[evolutionary-neural-architecture-search|Evolutionary neural architecture search]]: when gradient descent trains the weights, can evolution design the architecture, and does it beat random search? Regularized (aging) evolution against reinforcement-learning search, weight sharing, random-search baselines, an aging experiment on NAS-Bench-101, and population-based training.

### From my course work

- [[coevolving-soft-robots-with-neat|Coevolving soft robots with NEAT]]: what happens when the body evolves along with its controller, and how much can single runs show? The course's final project, a from-scratch NEAT that evolved voxel bodies and their controllers in EvoGym, presented as a single-run case study with the design of a controlled follow-up.

## Related topics

Neuroevolution relies on the selection and variation machinery of [[genetic-algorithms|genetic algorithms]]. Its problem of evolving structure parallels that of [[genetic-programming|genetic programming]], and NEAT's speciation is a form of the fitness sharing described in [[selection-pressure-and-premature-convergence|selection pressure and premature convergence]]. Evolving bodies and controllers together is an instance of [[parallel-and-coevolutionary-algorithms|coevolution]]. [[evolution-strategies|Evolution strategies]] are often used for weight-only neuroevolution at scale, and [[evolutionary-robotics|evolutionary robotics]] continues the soft-robot line of work.

## What comes next

Evaluating fitness is usually the expensive part of an evolutionary algorithm. Can it run in parallel, and what changes if the population is split, or if fitness depends on other evolving individuals? The next topic, [[parallel-and-coevolutionary-algorithms|parallel and coevolutionary algorithms]], begins with [[master-slave-parallel-evaluation|master-slave parallel evaluation]].

## References

- Stanley, K. O., and Miikkulainen, R. (2002). Evolving neural networks through augmenting topologies. *Evolutionary Computation*, 10(2), 99–127.
- Yao, X. (1999). Evolving artificial neural networks. *Proceedings of the IEEE*, 87(9), 1423–1447.
