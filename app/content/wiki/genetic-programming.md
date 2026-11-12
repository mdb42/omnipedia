---
title: Genetic Programming
summary: Evolving computer programs instead of parameter vectors, from Koza's program trees to symbolic regression, the problem of bloat, and linear, graph, and grammar-based representations.
tags: evolutionary computation, genetic programming, program synthesis
type: topic
course: csc-742
---

The polynomial $x^2 + x + 1$ is also a small program. Drawn as a tree, an addition at the root adds $x \times x$ to $x + 1$, and evaluating the tree from the leaves up returns the polynomial's value. Suppose we know only the function's values at 21 points between −1 and 1. Could an evolutionary algorithm find the program itself, its structure as well as its constants, without being told what form the answer takes?

**Genetic programming** (GP) is the branch of evolutionary computation that tries. Its individuals are programs. Classically each is a tree whose internal nodes are functions, such as addition or a conditional, and whose leaves are inputs and constants. Fitness comes from running a program on test cases and comparing its outputs with the desired ones. Crossover swaps subtrees between two parents, and mutation replaces a subtree with a new random one, so the size and shape of a solution are searched over too.

The idea has early roots in Friedberg's experiments of the late 1950s and in Cramer's tree-based representation of 1985. John Koza's 1992 book turned it into a general method, with working programs for problems from curve fitting to control. One of the earliest and still most widely used applications is symbolic regression: searching for a formula rather than fitting the coefficients of a chosen one. The same freedom of form causes GP's best-known problem, bloat: programs tend to grow without improving.

The topic runs in three steps:

- the representation: what a program tree is, how the first trees are made, and how the operators change them;
- the application: symbolic regression worked through, and the growth without improvement that its runs display;
- the alternatives: linear, graph, grammar-based and stack-based programs in place of trees.

Two examples run through the unit. The **quadratic** $x^2 + x + 1$, the course's example after Poli, Langdon and McPhee (2008), is small enough to evaluate, cross and score by hand. Koza's **quartic** $x^4 + x^3 + x^2 + x$ is the classic test for complete runs, and 30 seeded runs of it recur from article to article.

## Articles

### Representing and varying programs

- [[program-trees-in-genetic-programming|Program trees in genetic programming]]: what exactly does GP evolve, and what makes a set of building blocks usable? Prefix notation and running a tree; function and terminal sets, closure, strongly typed GP and sufficiency. Fitness cases, how fast the number of trees grows with depth, and how GP differs from a genetic algorithm.
- [[gp-initialization-and-variation|Initialization and variation in genetic programming]]: where do the first trees come from, and what do the operators do to them? The full, grow and ramped half-and-half methods measured over 10,000 trees, with a formula for their mean size. Subtree crossover and Koza's 90/10 rule, four mutations, and the evidence on crossover versus mutation.

### Applying it

- [[symbolic-regression|Symbolic regression]]: can GP recover a formula from data alone, and what does a formula that fits the data do elsewhere? Fitness and hits, linear scaling, and constants. Thirty seeded runs on each example and the programs they evolve, then extrapolation, overfitting on noisy data, and modern benchmarks.
- [[bloat-in-genetic-programming|Bloat in genetic programming]]: why do programs keep growing once growth no longer pays, and what can stop it? Introns, with 12 of the 27 nodes in one exact quartic solution doing nothing. The main explanations and the size evolution equation, and the methods of controlling size, four of them compared over 30 seeded runs of the quartic.

### Other representations

- [[gp-representations-beyond-trees|Genetic programming beyond trees]]: if a program is not a tree, what does a mutation do, and which parts of the genome count? Linear GP, Cartesian GP, grammatical evolution and Push, each decoded by hand into the quadratic. What Koza's list of human-competitive results shows, and program search with language models.

## Related topics

Genetic programming uses the selection schemes and population machinery of [[genetic-algorithms|genetic algorithms]] with a different representation. [[neuroevolution|Neuroevolution]] faces a similar problem of evolving structure as well as parameters, for neural networks rather than programs. [[evolutionary-computing-frontiers|Recent work]] combines program evolution with language models that propose the variations.

## What comes next

The programs in this topic compute with arithmetic and logic. What if the evolved structure is a neural network, whose weights and, in time, its topology both change? The next topic, [[neuroevolution|neuroevolution]], begins with [[fixed-topology-neuroevolution|fixed-topology neuroevolution]].

## References

- Koza, J. R. (1992). *Genetic Programming: On the Programming of Computers by Means of Natural Selection*. MIT Press.
- Poli, R., Langdon, W. B., and McPhee, N. F. (2008). *A Field Guide to Genetic Programming*. Lulu.com.
