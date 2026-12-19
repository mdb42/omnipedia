---
title: History of Evolutionary Computation
summary: How evolutionary computation grew from separate answers to separate problems. Turing's genetical search, Box's evolutionary operation, Fraser's genetic simulations, Friedberg's program-writing machine and Bremermann's optimization; evolution strategies in Berlin, evolutionary programming in San Diego, genetic algorithms in Ann Arbor and genetic programming; the merger of these schools in the 1990s; and the field today.
tags: evolutionary computation, foundations, history, genetic algorithms, evolution strategies
parent: evolutionary-computing-foundations
---

The evolutionary algorithm loop was invented several times, each time for a different problem. Isolated proposals from 1948 to 1962 (Turing, Box, Fraser, Friedberg, Bremermann) left no successors. Three schools then grew up independently. Evolution strategies (Berlin, from 1964) optimized noisy physical experiments with Gaussian mutation of real-valued variables and controlled step sizes. Evolutionary programming (San Diego, 1960s) evolved finite-state machines to predict symbols, by mutation alone. Genetic algorithms (Ann Arbor, 1960s and 1970s) came from Holland's theory of adaptation, with fixed-length strings and crossover. Genetic programming (Cramer, 1985; Koza, 1992) evolved program trees by subtree crossover. Each school's representation and main operator follow from its first problem. Conferences and journals from 1985 to 1999 merged the schools into one field, evolutionary computation.

The fastest evolutionary method on 50-bit OneMax in [[what-is-evolutionary-computation|the evolutionary algorithm loop]] kept a single string, changed it at random, and kept the change if the result was not worse. Two students in Berlin arrived at the same rule in 1964, changing the settings of a physical experiment rather than bits, while trying to reduce the drag of shapes in air flow. At about the same time, groups in San Diego and Ann Arbor built their own versions of the loop for quite different reasons. If every evolutionary algorithm follows one scheme, why did it take three decades to recognize them as one family, and why do the families still differ?

The short answer is that the loop was invented several times, each time as the answer to a different problem. Evolution strategies, evolutionary programming, genetic algorithms and genetic programming were developed by different people, in different places, and for two decades their communities barely met. The differences that remain between them, in representation, in the operators they rely on, and in their theory, are easiest to understand by asking what problem each was built to solve. **Evolutionary computation** is the umbrella name the merged field adopted in the early 1990s.

This article follows those problems in order. First comes the idea of evolution as search, which predates any working program, and then the isolated attempts of the 1950s. Next come the three schools of the 1960s, and genetic programming two decades later. Finally we follow the conferences and journals through which the schools merged, and the main lines of work since.

Many popular accounts reduce the history to a list of names and years. The dates here are taken from the original publications. Fogel (1998) reprints many of the early papers with commentary, and Beyer and Schwefel (2002) give a first-hand account of evolution strategies.

{{figure: timeline.svg | The events of this article on one time axis, one row per line of work. Notice that the early proposals of 1948 to 1962 had no successors in their own row. Evolution strategies, evolutionary programming and genetic algorithms all start between 1962 and 1964 and run in parallel for two decades. Genetic programming begins in 1985, the same year as the first genetic algorithms conference, and the shaded band from 1985 to 1999 marks the conferences and journals through which the schools merged into one field.}}

## Evolution as a kind of search

The idea that evolution is a search process, and that a machine might use the same process, came before any working implementation. In 1948 Alan Turing wrote a report for the National Physical Laboratory, "Intelligent Machinery," on how a machine might come to show intelligent behavior. It remained unpublished for twenty years. It was first printed in 1968, and the edition cited here appeared in 1969 (Turing, 1969). In it Turing distinguished three kinds of search:

- the intellectual search carried out by a brain;
- the cultural search carried out by a community;
- the "genetical or evolutionary search" by which nature looks for a combination of genes, judged by its survival value.

Turing returned to the analogy in 1950. Rather than programming an adult mind directly, he proposed building a simple "child machine" and educating it. He compared the search for a good child machine to evolution. The machine's structure corresponded to hereditary material, changes to the machine to mutation, and the judgment of the experimenter to natural selection. He expected the experimenter, applying intelligence, to be faster than blind selection (Turing, 1950). [[introduction-to-artificial-intelligence|Introduction to Artificial Intelligence]] places the same paper in the history of AI.

Neither paper described an algorithm. But both framed learning and design as search over a space of candidates, guided by a measure of success, which is the frame the loop still uses.

## Early attempts, 1955 to 1965

The first concrete uses of the idea came in the 1950s, from people with quite different aims.

**Improving a chemical plant.** George Box, a statistician at Imperial Chemical Industries, faced a practical problem. A process that ran best at certain conditions in the laboratory rarely ran best at the same conditions in a full-scale plant. And there were too few specialists to run experiments on every plant. His answer, presented in 1955 and published as **evolutionary operation** (Box, 1957), was to make the plant run its own experiment during normal production.

Operators cycled through a small planned set of variants around the standard conditions, such as slightly higher and lower temperatures and concentrations. They recorded the results, and moved the standard conditions when the evidence showed that a variant was better. Box drew the analogy with evolution explicitly, comparing the adjustment of process variables to natural selection. The method used no computer at all. Yet it contained the essential loop: vary, measure, keep what works, repeat.

**Simulating genetics.** Alex Fraser, a geneticist in Australia, used digital computers to simulate reproduction, segregation and selection in populations of organisms. He wanted to study how genetic linkage affects the response to selection (Fraser, 1957). His purpose was biological, not to solve engineering problems. But his programs held a population of genotypes in the machine and bred them under selection, which is close to what genetic algorithms would later do.

**Evolving programs.** Richard Friedberg at IBM attempted something far more ambitious: a machine that would learn to write programs for a simple simulated computer (Friedberg, 1958; Friedberg, Dunham, and North, 1959). Programs were generated at random and run on simple tasks. Individual instructions that appeared in successful programs were made more likely to appear again.

**Example (credit to single instructions).** Giving credit to single instructions found in successful programs is a poor guide even on simple tasks, because a program succeeds through instructions working together, not through any one of them. The machine learned some very simple tasks. But Minsky (1961) observed that it took about a thousand times longer than pure chance would, and that the later improvements did little more than make the search more random. He attributed the failure to **credit assignment**: success belongs to groups of instructions working together, not to each instruction in isolation. Program evolution was set aside for a generation.

**Optimization by evolution.** Hans-Joachim Bremermann, a mathematician at Berkeley, proposed treating evolution, with both mutation and recombination, explicitly as a method of optimization (Bremermann, 1962). The same paper also considered limits that quantum theory places on data processing. That line of work gave its name to the Bremermann limit on computation.

These efforts had no common community or vocabulary. Each was an isolated answer to a local problem. Computers of the time were also too slow and too scarce for most of the ideas to be tested at any scale. The traditions that lasted came from groups that kept working on one problem for years.

## Three schools, three problems

In the 1960s three groups, unaware of one another for years, built such traditions.

### Evolution strategies: Berlin, from 1964

At the Technical University of Berlin, Ingo Rechenberg and Hans-Paul Schwefel, then students, were trying to optimize shapes in fluid flow experimentally. Their targets were bodies with minimal drag, or a plate made of jointed segments set in a turbulent air stream. The objective could only be measured, and measurements were noisy. The standard methods borrowed from numerical mathematics performed badly: changing one variable at a time, or following an estimated gradient.

The decisive experiment, in June 1964, showed that a simple randomized rule did better than both (Rechenberg, 1965; Beyer and Schwefel, 2002). The rule had two parts:

1. change all variables at once, slightly and at random;
2. keep the new setting if it is not worse, and otherwise go back.

With one parent and one offspring per generation, this is what was later called the **$(1+1)$ evolution strategy**.

**Example (the Berlin rule and the $(1+1)$ EA).** The Berlin rule and the $(1+1)$ EA that solved 50-bit OneMax in [[what-is-evolutionary-computation|the evolutionary algorithm loop]] share their selection and differ in their mutation. The selection is the same: one parent, one child, and the child replaces the parent if it is at least as good. What differs is the representation and therefore the mutation. The $(1+1)$ EA flips bits of a string. The Berlin rule changes the settings of an experiment by small random amounts, at first in discrete steps and later by Gaussian noise on continuous variables. Choosing the size of those amounts became the central question of the school.

The method was soon used on other experiments. The most striking was the design of a supersonic two-phase flow nozzle, whose segments could be duplicated or deleted, so that the number of variables itself evolved (Schwefel, 1968; Klockgether and Schwefel, 1970). Three theses then set the direction of the school.

- **Schwefel's diploma thesis (1965)** found that mutations restricted to small discrete steps could leave the search stuck. That led to continuous variables with Gaussian mutations (Beyer and Schwefel, 2002).
- **Rechenberg's dissertation of 1971**, published as a book in 1973, analyzed the $(1+1)$ strategy on model functions. It found that the best mutation size corresponds to a success probability of about one fifth, the basis of the [[one-fifth-success-rule|one-fifth success rule]] for adapting it. Rechenberg also simulated a first strategy with several parents and recombination.
- **Schwefel's dissertation (1975)** compared evolution strategies with classical numerical optimization methods. It introduced the $(\mu + \lambda)$ and $(\mu, \lambda)$ strategies with many offspring per generation, together with the [[mu-lambda-selection-and-self-adaptation|self-adaptation]] of mutation parameters. His book appeared in English as *Numerical Optimization of Computer Models* (Schwefel, 1981).

The origin explains the character of [[evolution-strategies|evolution strategies]]. Real-valued parameters, mutation as the main operator, and a strong emphasis on controlling step sizes were all inherited from experimental engineering optimization.

### Evolutionary programming: San Diego, 1960s

Lawrence Fogel, working in San Diego, approached the problem from artificial intelligence. He treated the ability to predict an environment as central to intelligent behavior. He asked whether a machine could evolve that ability rather than be programmed with it (Fogel, 1962).

**Evolutionary programming** took shape in the 1966 book *Artificial Intelligence through Simulated Evolution*, by Fogel, Alvin Owens and Michael Walsh. The environment was a sequence of symbols, and the individuals were finite-state machines that tried to predict the next symbol. Offspring were produced by mutating a parent machine, for example by adding or deleting a state or changing a transition. Parents and offspring then competed on their predictions for a place in the next population. The original experiments used mutation alone.

### Genetic algorithms: Ann Arbor, 1960s and 1970s

John Holland at the University of Michigan was less interested in solving a particular problem than in a theory of adaptation. He asked how any system, natural or artificial, could improve its performance in an environment it does not fully know (Holland, 1962). His students tested the ideas in dissertations, among them Bagley (1967), whose title already spoke of "genetic and correlation algorithms."

Holland's book *Adaptation in Natural and Artificial Systems* (1975) set out the **genetic algorithm**: a population of fixed-length strings, selection in proportion to fitness, and crossover as the main source of new candidates, with mutation in a supporting role. It also gave the [[schema-theorem|schema theorem]]. The theorem is an account of how selection and crossover together process the many patterns of bits shared by strings in the population.

The same year, Kenneth De Jong's dissertation studied how genetic algorithms behave in practice. It measured the effect of population size, mutation rate and crossover on a suite of test functions that became a standard benchmark (De Jong, 1975; see [[de-jong-test-functions-ga|De Jong test functions]]). David Goldberg's textbook (1989) brought genetic algorithms to a wide audience of engineers. For many people outside the field, "genetic algorithm" became the name for the whole subject. The course returns to the algorithm itself in [[genetic-algorithms|genetic algorithms]].

### Genetic programming

Friedberg's goal of evolving programs returned in the 1980s with a different representation. Cramer (1985) presented two languages for evolving programs at the first International Conference on Genetic Algorithms. In the second, programs had a tree structure and crossover exchanged subtrees. He judged the first too sensitive to the position of each element for crossover to pass on useful substructures.

John Koza developed the idea into **genetic programming**. Programs are represented as trees of functions and terminals, in the style of Lisp expressions, and crossover swaps subtrees between parents. His book *Genetic Programming: On the Programming of Computers by Means of Natural Selection* (Koza, 1992) demonstrated the method on a wide range of problems and established it as a fourth branch.

**Example (tree crossover and credit assignment).** Tree crossover addresses the credit-assignment problem that Friedberg's machine failed on, because it moves groups of instructions instead of single ones. Where Friedberg had credited individual instructions, tree crossover moves whole subexpressions. A subtree is a group of operations that already works together, which is the kind of unit Minsky had argued was the real carrier of credit. The [[program-trees-in-genetic-programming|program trees]] article describes the representation, and [[genetic-programming|genetic programming]] covers the method in full.

### The schools side by side

Each school's defaults follow from its first problem. The table restates the sections above. The [[what-is-evolutionary-computation|evolutionary algorithm loop]] shows how the same scheme accommodates all four.

| School | First problem | What an individual is | Main source of variation |
|---|---|---|---|
| Evolution strategies | Shapes in air flow, measured in noisy experiments | A vector of real-valued parameters | Gaussian mutation of all variables at once, with adapted step sizes |
| Evolutionary programming | Predicting the next symbol of a sequence | A finite-state machine | Mutation alone: add or delete a state, change a transition |
| Genetic algorithms | A general theory of adaptation | A fixed-length string | Crossover, with mutation in support |
| Genetic programming | Writing programs | A tree of functions and terminals | Crossover that swaps subtrees |

Read by column, the table suggests a reason for the slow merger, beyond the language and geography described below. This is an interpretation, not a documented cause.

- Evolution strategies came from experimental optimization of a few real-valued variables. Their early theory concerned the size of mutation steps, as in Rechenberg's one-fifth rule.
- Genetic algorithms came from a theory of adaptation. Their early theory concerned how selection and crossover process patterns of bits, as in Holland's schema theorem.

The two communities were answering different questions with what turned out to be the same loop. What finally brought them together was a series of shared conferences and journals, set out in the next section.

## One field

Through the 1970s and much of the 1980s the schools developed separately. The European work on evolution strategies was published mostly in German. The American genetic algorithm and evolutionary programming communities had little contact with each other. A series of conferences and journals then brought them together:

- **1985:** the first International Conference on Genetic Algorithms, at Carnegie-Mellon University in Pittsburgh, with Holland as conference chair (Grefenstette, 1985).
- **1990:** the first workshop on Parallel Problem Solving from Nature (PPSN), in Dortmund (Schwefel and Männer, 1991).
- **1993:** the first issue of the journal *Evolutionary Computation*, from MIT Press. By then the umbrella term had come into use, and the journal's title adopted it.
- **1994:** the first IEEE Conference on Evolutionary Computation, held within the IEEE World Congress on Computational Intelligence.
- **1997:** the first issue of *IEEE Transactions on Evolutionary Computation*. It opened with a survey of the field's history by Bäck, Hammel, and Schwefel (1997). The same issue carried Wolpert and Macready's [[no-free-lunch-theorems|no free lunch theorems]].
- **1999:** the first Congress on Evolutionary Computation (CEC), in Washington, D.C., and the first Genetic and Evolutionary Computation Conference (GECCO), in Orlando. GECCO was a joint meeting of the genetic algorithms conference and the annual genetic programming conference.

Contact between the schools changed each of them. Genetic algorithms adopted real-valued representations and the selection schemes of evolution strategies. Evolution strategies added recombination. Textbooks such as Eiben and Smith (2015, chs. 2–3) now present the four branches as dialects of one scheme, distinguished mainly by their customary representations and operators.

## The field today

The main lines since the merger extend rather than replace the classical algorithms.

- **Adaptive search distributions.** The covariance matrix adaptation evolution strategy, [[cma-es|CMA-ES]] (Hansen and Ostermeier, 2001), learns the shape of the mutation distribution from the path of the search. It is now a standard method for difficult continuous optimization.
- **Several objectives.** Algorithms such as [[nsga-ii|NSGA-II]] (Deb, Pratap, Agarwal, and Meyarivan, 2002) evolve a whole set of trade-off solutions in one run.
- **Theory.** Runtime analysis now gives exact bounds for simple algorithms on defined problems. For example, the $(1+1)$ EA needs $\Theta(n \log n)$ evaluations in expectation on any linear function of $n$ bits whose weights are all non-zero (Droste, Jansen, and Wegener, 2002), the result behind its cost on OneMax.
- **Evolution and machine learning.** Salimans, Ho, Chen, Sidor, and Sutskever (2017) showed that an evolution strategy could train neural network policies for reinforcement learning benchmarks. It scaled to over a thousand parallel workers, learned 3D humanoid walking in about ten minutes, and reached results competitive with standard reinforcement learning on most Atari games after an hour of training. [[neuroevolution|Neuroevolution]] evolves neural networks, and methods such as [[neat-augmenting-topologies|NEAT]] evolve their structure as well as their weights.
- **Language models as variation operators.** AlphaEvolve (Novikov et al., 2025) runs an evolutionary loop in which a large language model proposes changes to programs and automated evaluators score them. Among its reported results is a procedure for multiplying two $4 \times 4$ complex-valued matrices with 48 scalar multiplications. In the terms of this article, it is a new answer to Friedberg's problem: a far more capable mutation operator for programs. The [[alphaevolve-llm-guided-evolution|AlphaEvolve]] article examines its results.

The questions that separated the early schools are still the questions an algorithm designer faces: which representation, how much to rely on recombination, how to control mutation. The history shows why there is no single answer. Each school chose well for the problem in front of it.

## What we have learned

Evolutionary computation was not designed as one family. After isolated attempts in the 1950s, three schools grew from three problems: noisy engineering experiments in Berlin, prediction by finite-state machines in San Diego, and a theory of adaptation in Ann Arbor. Genetic programming later revived Friedberg's goal with a representation suited to his credit-assignment problem. Each school's representation and main operator follow from its first problem, and through the meetings of 1985 to 1999 the schools came to see that they all run the same loop.

Every school also took its vocabulary from biology: genes, mutation, crossover, fitness and selection. The next article, [[natural-selection-for-computer-scientists|natural selection for computer scientists]], compares each word with what biologists mean by it. It shows that an evolutionary algorithm keeps the three conditions natural selection needs and reshapes almost everything else, fitness above all.

## References

- Bäck, T., Hammel, U., and Schwefel, H.-P. (1997). Evolutionary computation: Comments on the history and current state. *IEEE Transactions on Evolutionary Computation*, 1(1), 3–17.
- Bagley, J. D. (1967). *The Behavior of Adaptive Systems Which Employ Genetic and Correlation Algorithms*. Doctoral dissertation, University of Michigan.
- Beyer, H.-G., and Schwefel, H.-P. (2002). Evolution strategies: A comprehensive introduction. *Natural Computing*, 1(1), 3–52.
- Box, G. E. P. (1957). Evolutionary operation: A method for increasing industrial productivity. *Applied Statistics*, 6(2), 81–101.
- Bremermann, H. J. (1962). Optimization through evolution and recombination. In M. C. Yovits, G. T. Jacobi, and G. D. Goldstein (eds.), *Self-Organizing Systems 1962*, 93–106. Spartan Books.
- Cramer, N. L. (1985). A representation for the adaptive generation of simple sequential programs. In J. J. Grefenstette (ed.), *Proceedings of the First International Conference on Genetic Algorithms and Their Applications*, 183–187. Lawrence Erlbaum.
- De Jong, K. A. (1975). *An Analysis of the Behavior of a Class of Genetic Adaptive Systems*. Doctoral dissertation, University of Michigan.
- Deb, K., Pratap, A., Agarwal, S., and Meyarivan, T. (2002). A fast and elitist multiobjective genetic algorithm: NSGA-II. *IEEE Transactions on Evolutionary Computation*, 6(2), 182–197.
- Droste, S., Jansen, T., and Wegener, I. (2002). On the analysis of the (1+1) evolutionary algorithm. *Theoretical Computer Science*, 276(1–2), 51–81.
- Eiben, A. E., and Smith, J. E. (2015). *Introduction to Evolutionary Computing*, 2nd ed., chapters 2 and 3. Springer.
- Fogel, D. B. (ed.) (1998). *Evolutionary Computation: The Fossil Record*. IEEE Press.
- Fogel, L. J. (1962). Autonomous automata. *Industrial Research*, 4, 14–19.
- Fogel, L. J., Owens, A. J., and Walsh, M. J. (1966). *Artificial Intelligence through Simulated Evolution*. Wiley.
- Fraser, A. S. (1957). Simulation of genetic systems by automatic digital computers. I. Introduction. *Australian Journal of Biological Sciences*, 10(4), 484–491.
- Friedberg, R. M. (1958). A learning machine: Part I. *IBM Journal of Research and Development*, 2(1), 2–13.
- Friedberg, R. M., Dunham, B., and North, J. H. (1959). A learning machine: Part II. *IBM Journal of Research and Development*, 3(3), 282–287.
- Goldberg, D. E. (1989). *Genetic Algorithms in Search, Optimization, and Machine Learning*. Addison-Wesley.
- Grefenstette, J. J. (ed.) (1985). *Proceedings of the First International Conference on Genetic Algorithms and Their Applications*. Lawrence Erlbaum.
- Hansen, N., and Ostermeier, A. (2001). Completely derandomized self-adaptation in evolution strategies. *Evolutionary Computation*, 9(2), 159–195.
- Holland, J. H. (1962). Outline for a logical theory of adaptive systems. *Journal of the ACM*, 9(3), 297–314.
- Holland, J. H. (1975). *Adaptation in Natural and Artificial Systems*. University of Michigan Press.
- Klockgether, J., and Schwefel, H.-P. (1970). Two-phase nozzle and hollow core jet experiments. In D. G. Elliott (ed.), *Proceedings of the 11th Symposium on Engineering Aspects of Magnetohydrodynamics*, 141–148. California Institute of Technology.
- Koza, J. R. (1992). *Genetic Programming: On the Programming of Computers by Means of Natural Selection*. MIT Press.
- Minsky, M. (1961). Steps toward artificial intelligence. *Proceedings of the IRE*, 49(1), 8–30.
- Novikov, A., Vũ, N., Eisenberger, M., Dupont, E., Huang, P.-S., Wagner, A. Z., Shirobokov, S., Kozlovskii, B., Ruiz, F. J. R., Mehrabian, A., Kumar, M. P., See, A., Chaudhuri, S., Holland, G., Davies, A., Nowozin, S., Kohli, P., and Balog, M. (2025). AlphaEvolve: A coding agent for scientific and algorithmic discovery. arXiv:2506.13131.
- Rechenberg, I. (1965). *Cybernetic Solution Path of an Experimental Problem*. Royal Aircraft Establishment, Library Translation 1122.
- Rechenberg, I. (1973). *Evolutionsstrategie: Optimierung technischer Systeme nach Prinzipien der biologischen Evolution*. Frommann-Holzboog.
- Salimans, T., Ho, J., Chen, X., Sidor, S., and Sutskever, I. (2017). Evolution strategies as a scalable alternative to reinforcement learning. arXiv:1703.03864.
- Schwefel, H.-P. (1965). *Kybernetische Evolution als Strategie der experimentellen Forschung in der Strömungstechnik*. Diploma thesis, Technical University of Berlin.
- Schwefel, H.-P. (1968). *Experimentelle Optimierung einer Zweiphasendüse, Teil I*. Technical Report 35, AEG Research Institute, Berlin.
- Schwefel, H.-P. (1975). *Evolutionsstrategie und numerische Optimierung*. Doctoral dissertation, Technical University of Berlin.
- Schwefel, H.-P. (1981). *Numerical Optimization of Computer Models*. Wiley.
- Schwefel, H.-P., and Männer, R. (eds.) (1991). *Parallel Problem Solving from Nature: 1st Workshop, PPSN I, Dortmund, October 1–3, 1990*. Lecture Notes in Computer Science 496. Springer.
- Turing, A. M. (1950). Computing machinery and intelligence. *Mind*, 59(236), 433–460.
- Turing, A. M. (1969). Intelligent machinery. In B. Meltzer and D. Michie (eds.), *Machine Intelligence 5*, 3–23. Edinburgh University Press. (Written in 1948; first printed in 1968.)
