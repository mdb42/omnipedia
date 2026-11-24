---
title: Speciation in NEAT
summary: How NEAT protects new network structure by dividing its population into species. The compatibility distance and the coefficients the original experiments used, assignment of genomes to species by representatives, explicit fitness sharing and offspring allocation, stagnation and elitism, dynamic thresholds that target a species count, and an experiment on XOR with speciation switched on and off and with different thresholds.
tags: evolutionary computation, neuroevolution, NEAT, speciation, fitness sharing, niching
topic: neuroevolution
---

NEAT places each genome in the first species whose representative lies within a threshold $\delta_t$ of it, by the compatibility distance $\delta = c_1 E/N + c_2 D/N + c_3 \overline{W}$ ($c_1 = c_2 = 1.0$, $c_3 = 0.4$, $\delta_t = 3.0$ in the 2002 XOR and pole-balancing experiments). Explicit fitness sharing then gives each species offspring in proportion to its mean fitness, so a new topology competes mainly with networks like itself. In the paper's ablation on double pole balancing, NEAT without speciation failed in 25% of runs and needed 25,600 evaluations against 3,600. In our XOR experiment (30 seeds, minimal start), switching speciation off left only 12 runs solved, with hidden neurons near the 3% add-node rate; thresholds of 4.0 and 6.0 lost 2 and 4 runs. The distance measures genomes, not behavior.

In the [[neat-augmenting-topologies|NEAT article]], splitting one connection of a minimal OR network gave it a hidden neuron, the structure XOR needs. It also dropped the network's fitness from 8.87 to 6.21. The rest of the population, smaller networks whose weights have had many generations to settle, keeps its fitness. Under ordinary selection the new structure is compared directly with them and removed. This article describes how NEAT lets a network carrying the structure the task eventually needs survive long enough for its weights to be tuned.

NEAT grows neural networks by mutation, and both of its structural mutations usually make a network worse before they make it better. The add-node mutation splits an existing connection in two and puts a new hidden neuron in the middle. The add-connection mutation links two neurons that were not linked, with a random weight. A new hidden neuron changes the function the network computes, adds weights that have not been tuned, and adds dimensions to the space that mutation must search. Stanley and Miikkulainen (2002, §3.2) put it plainly. Smaller structures optimize faster, and adding structure usually lowers fitness at first. So recently augmented networks "have little hope of surviving more than one generation", even when the structure they carry is what the task eventually needs.

NEAT's answer is **speciation**: it divides the population into **species** of similar networks and makes networks compete mainly within their own species. A new topology starts a species of its own, or joins a small one. There it is compared with networks like itself and has time to tune its weights. This article is the unit's full treatment of speciation and the compatibility distance; the NEAT article summarizes them, and [[cppns-and-hyperneat|CPPNs and HyperNEAT]] and the course's soft-robot project build on them.

First we look at the paper's evidence that speciation matters. Then we follow the mechanism step by step: how NEAT measures similarity, how it assigns genomes to species, and how it shares fitness and allocates offspring. Next come the rules that end protection, and the dynamic thresholds later implementations use to keep the number of species under control. Finally we run an experiment on XOR that switches speciation off and varies the threshold that defines a species. Fitness sharing in general is described in [[selection-pressure-and-premature-convergence|selection pressure and premature convergence]]; this article applies it to species.

## What speciation buys: the paper's ablation

Stanley and Miikkulainen (2002, §5) tested the claim by removing speciation from NEAT. They ran double pole balancing with velocity inputs. Removing speciation alone would have been uninformative: without protection, no structural innovation survives, and every network stays minimal. So the nonspeciated version started from a population of random topologies, which supplies structural diversity without speciation.

The results, over 20 runs of the nonspeciated version and 120 of full NEAT:

- the nonspeciated version failed to find a solution within 1,000 generations 25% of the time;
- when it succeeded, it needed on average 25,600 evaluations;
- full NEAT needed 3,600, with no failures.

The authors traced the slowdown to convergence. Within about 10 generations, the population collapsed onto whichever topology happened to perform best at the start, on average one with about 5 hidden neurons. Smaller networks that would have optimized faster never got the chance (Stanley and Miikkulainen, 2002, §5.5).

The same study found that each of NEAT's other components also mattered: starting minimally, and crossover by historical markings. The components depend on one another. Speciation can only measure similarity because historical markings line up genes. That measure of similarity is the first piece of the mechanism.

## The compatibility distance

Speciation needs a measure of how different two genomes are. For networks of different shapes this is hard in general. Two networks can compute the same function with their neurons in different orders, the competing conventions problem described in [[fixed-topology-neuroevolution|evolving neural network weights]].

NEAT sidesteps the problem with the **innovation numbers** on its connection genes. Two genes with the same innovation number descend from the same mutation. So lining genomes up by innovation number shows how much history they share.

When two genomes are aligned, genes present in both are **matching**. Genes present in only one are **disjoint** if they fall within the range of the other genome's innovation numbers, and **excess** if they lie beyond it. Here is the idea in one sentence: the more unshared history two genomes carry, and the more their shared genes' weights have drifted apart, the farther apart they are. The **compatibility distance** combines the three counts:

$$\delta = \frac{c_1 E}{N} + \frac{c_2 D}{N} + c_3 \overline{W}.$$

The symbols are:

- $E$, the number of excess genes;
- $D$, the number of disjoint genes;
- $\overline{W}$, the average absolute weight difference of the matching genes (disabled genes included);
- $N$, the number of genes in the larger genome;
- $c_1$, $c_2$, $c_3$, coefficients that set the importance of each term.

The paper allows $N = 1$ when both genomes are small, fewer than 20 genes (Stanley and Miikkulainen, 2002, §3.3).

### A worked example

Genome A has connection genes with innovation numbers 0 to 4. Genome B has 0, 1, 2, 5, 6 and 7. Genes 0, 1 and 2 match. A's highest innovation number is 4, so B's genes 5, 6 and 7 lie beyond A's range and are excess ($E = 3$). A's genes 3 and 4 lie within B's range, which goes up to 7, and are disjoint ($D = 2$).

The matching weights are $0.5$ and $0.9$, $-1.0$ and $-0.4$, and $0.2$ and $0.2$, so $\overline{W} = (0.4 + 0.6 + 0)/3 = 0.333$. Both genomes have fewer than 20 genes, so $N = 1$. With $c_1 = c_2 = 1.0$ and $c_3 = 0.4$,

$$\delta = 3 + 2 + 0.4 \times 0.333 = 5.133.$$

That is above a threshold of 3.0, so A and B belong to different species.

**Example (dividing by the genome size).** If $N$ were the size of the larger genome, 6, instead of 1, A and B would share a species at threshold 3.0. The structural terms would shrink to $5/6 = 0.833$, and $\delta$ to $0.833 + 0.4 \times 0.333 = 0.967$, well inside the threshold. The small-genome rule keeps every structural difference significant while networks are small.

Now take genome C, a copy of A with every weight raised by 1.0 and one new connection gene, innovation 5. Then $E = 1$, $D = 0$ and $\overline{W} = 1.0$. With $c_3 = 0.4$, $\delta = 1 + 0.4 = 1.4$, and C shares A's species at threshold 3.0.

The paper's hardest task used different settings, described next: $c_3 = 3.0$ and threshold 4.0. With them, $\delta = 1 + 3.0 = 4.0$. That is not below 4.0, so C would found a new species. (This uses the strict comparison of `neat.py`, explained under "Assigning genomes to species". If a distance equal to the threshold counts as compatible, as it does in the paper's sharing function, C stays with A.) The weight coefficient decides whether networks of the same shape but different weights count as different species.

The script `tools/experiments/evolution/speciation.py` computes both examples with the distance function of the NEAT implementation in `tools/experiments/evolution/neat.py`.

### The coefficients the experiments used

There are no standard values for $c_1$, $c_2$, $c_3$ and the threshold $\delta_t$. Each published experiment chose its own:

| Experiment | Population | $c_1$ | $c_2$ | $c_3$ | $\delta_t$ |
|---|---|---|---|---|---|
| XOR and double pole balancing with velocities (Stanley and Miikkulainen, 2002) | 150 | 1.0 | 1.0 | 0.4 | 3.0 |
| Double pole balancing without velocities (Stanley and Miikkulainen, 2002) | 1,000 | 1.0 | 1.0 | 3.0 | 4.0 |
| Robot duel, competitive coevolution (Stanley and Miikkulainen, 2004) | 256 per population | 1.0 | 1.0 | 2.0 | 3.0 at the start, then adjusted |
| HyperNEAT visual discrimination (Gauci and Stanley, 2007) | 100 | 2.0 | 2.0 | 1.0 | 6.0 at the start, then adjusted |

In the 2002 paper, the hardest task, with the population of 1,000, raised $c_3$ to 3.0 "to allow for finer distinctions between species based on weight differences". A larger population has room for more species. The same task raised $\delta_t$ to 4.0 to make room for the larger weight term (Stanley and Miikkulainen, 2002, §4.1). The authors describe the parameter values as found experimentally, and performance as robust to moderate variations in them.

Later work changed the formula too. The 2004 experiments fixed $N$ at 1 throughout. Extensions add terms: CPPN-NEAT, which evolves networks with mixed activation functions, adds a count of activation functions that differ between two genomes (Stanley, 2007; see [[cppns-and-hyperneat|CPPNs and HyperNEAT]]).

A distance alone does not make species. The next step fixes which genomes each new genome is compared with.

## Assigning genomes to species

NEAT keeps an ordered list of species. Each species is represented by a random member from the previous generation. Every genome of the new generation is compared with the representatives in order, and placed in the first species whose representative is within $\delta_t$ of it. So no genome belongs to two species. A genome compatible with no representative founds a new species and becomes its representative (Stanley and Miikkulainen, 2002, §3.3). Species left without members disappear.

The paper does not say on which side a distance exactly equal to $\delta_t$ falls when genomes are placed. Its sharing function, given below, counts $\delta = \delta_t$ as within the species. The 2004 paper states the placement test as a distance less than $\delta_t$ (Stanley and Miikkulainen, 2004, §3.3). The implementation `neat.py`, which runs every experiment on this page, places a genome in a species only when $\delta$ is strictly below $\delta_t$, and the worked examples here follow that rule.

Comparing with one representative, rather than with every member, makes assignment cheap: at most one distance per existing species for each genome. The paper notes that the average distance to all members of a species could be used instead. But comparing with a single genome is sufficient in practice and takes constant time.

The cost is some arbitrariness, in two forms:

- A genome may be within $\delta_t$ of two representatives. It is placed in whichever comes first in the list.
- Members of one species can be more than $\delta_t$ apart from each other, since each is only compared with the representative.

### A worked assignment

Both effects appear in a small example, computed by `tools/experiments/evolution/speciation_worked.py` (Part 1) with $c_1 = c_2 = 1.0$, $c_3 = 0.4$, $\delta_t = 3.0$ and $N = 1$. Two species survive from the previous generation, in this order:

- S1, whose representative R1 has connection genes with innovation numbers 0 to 2;
- S2, whose representative R2 has genes 0 to 4.

Five genomes of the new generation arrive in order. Each row gives the distance to each representative tried, with the excess and disjoint counts and the mean weight difference $\overline{W}$ of the matching genes, rounded to three decimals:

| Genome | Innovations | To R1: $E$, $D$, $\overline{W}$, $\delta$ | To R2: $E$, $D$, $\overline{W}$, $\delta$ | Placed in |
|---|---|---|---|---|
| G1 | 0, 1, 2, 3 | 1, 0, 0.133, **1.053** | not tried | S1 |
| G2 | 0, 1, 2, 5, 6 | 2, 0, 0.133, **2.053** | not tried | S1 |
| G3 | 0, 1, 2, 3, 4, 7 | 3, 0, 1.000, 3.400 | 1, 0, 0.180, **1.072** | S2 |
| G4 | 0, 1, 2, 3 | 1, 0, 0.833, **1.333** | not tried (would be 1.060) | S1 |
| G5 | 0, 1, 6, 7, 8, 9 | 4, 1, 1.750, 5.700 | 4, 3, 1.750, 7.700 | new species S3 |

G3 has three genes beyond R1's largest innovation number, 2. So it is too far from R1 and goes on to R2, where it fits. G5 shares only genes 0 and 1 with either representative. It founds a third species and becomes its representative for the rest of the generation.

**Example (the order effect).** G4 joins S1, although it is closer to R2 (1.060) than to R1 (1.333). R1 is tried first and is within the threshold, so R2 is never consulted. That is the order effect.

S1 also ends with members that are not compatible with each other. G1 and G2 differ by one disjoint gene (3) and two excess genes (5 and 6), so $\delta(\text{G1}, \text{G2}) = 3.107$. G4 has the same innovation numbers as G1, so G2 and G4 differ by the same three genes, and with their own weights $\delta(\text{G2}, \text{G4}) = 3.280$. Both pairs are farther apart than $\delta_t$, yet all three share a species, because each is close to R1. A species is a set of genomes near one reference point, not a cluster in which every pair is similar.

## Explicit fitness sharing and offspring allocation

Grouping alone does not protect anything. What matters is how species compete for places in the next generation. NEAT uses **explicit fitness sharing** (Goldberg and Richardson, 1987), described in general form in [[selection-pressure-and-premature-convergence|selection pressure and premature convergence]].

Here is the idea in plain words: each genome's fitness is divided by the number of genomes near it. A crowded region of the search space then earns no more in total than a sparse one. Formally,

$$f'_i = \frac{f_i}{\sum_{j=1}^{n} \mathrm{sh}\big(\delta(i, j)\big)},$$

where $f_i$ is genome $i$'s fitness, $f'_i$ its adjusted fitness, and $n$ the population size. The sharing function $\mathrm{sh}$ is 0 if $\delta(i, j)$ is above the threshold $\delta_t$ and 1 otherwise. The paper takes the denominator to be the size of $i$'s species, since species are already formed with the same threshold (Stanley and Miikkulainen, 2002, §3.3).

Each species then receives a number of offspring proportional to the sum of its members' adjusted fitnesses. With every member's fitness divided by the species size, that sum is simply the species' **mean** fitness: for a species $s$ with $n_s$ members, $\sum_{i \in s} f_i / n_s$.

### Three species, worked through

The effect is easiest to see with numbers, from Part 1b of `speciation.py`. Suppose a population of 10 has three species:

| Species | Raw fitnesses | Raw total | Share of raw | Adjusted total (mean) | Share of adjusted | Offspring of 10 |
|---|---|---|---|---|---|---|
| S1 | 9, 9, 9, 8, 8, 8 | 51 | 0.586 | 8.5 | 0.347 | 3.47 |
| S2 | 12, 10, 8 | 30 | 0.345 | 10.0 | 0.408 | 4.08 |
| S3 | 6 | 6 | 0.069 | 6.0 | 0.245 | 2.45 |

Allocated by raw fitness, the large species S1 would take nearly 6 of the 10 places, and the single network in S3 less than one. Allocated by adjusted fitness, the species with the best average, S2, takes the most. S3, a lone network that might carry a new topology, gets more than two offspring, even though its fitness is the lowest in the population.

**Example (a species that doubles).** If S1 doubled to 12 members, each fitness value appearing twice, its share of the adjusted total would not grow. Its adjusted total is its mean fitness, and the mean is still 8.5, so its share stays 0.347. A species cannot grow merely by being large: as it grows, each member's share shrinks.

Fractional allocations must be rounded to whole offspring. The paper does not say how, and `neat.py` uses the largest-remainder method.

Within each species, the lowest-performing members are then removed. The population is replaced entirely by offspring of the remaining members of each species (Stanley and Miikkulainen, 2002, §3.3). Parents are normally chosen from the same species. In the paper's experiments a small fraction of matings, 0.001, crossed species.

## Stagnation and elitism

Protection has to end somewhere. Otherwise species that will never improve would hold places indefinitely. The 2002 experiments used three rules (Stanley and Miikkulainen, 2002, §3.3 and §4.1):

- **Species stagnation.** If a species' maximum fitness did not improve for 15 generations, its networks were not allowed to reproduce.
- **Population stagnation.** In the rare case that the fitness of the whole population did not improve for more than 20 generations, only the top two species were allowed to reproduce. This refocuses the search on the most promising regions.
- **Elitism.** The champion of each species with more than five networks was copied into the next generation unchanged.

Later work varied these rules. The 2004 robot-duel experiments, for example, prevented stagnation differently: the lowest-performing species over 30 generations old was not allowed to reproduce (Stanley and Miikkulainen, 2004, Appendix A). Competitive coevolution itself, in which individuals are scored by contests against other evolving individuals, is the subject of [[competitive-coevolution|Competitive Coevolution]].

The paper's stagnation rule states no exception for the species holding the best network in the population. That species can therefore be removed if the whole population stalls. `neat.py` departs from the rule by exempting it.

## Dynamic thresholds

The rules so far assume a fixed $\delta_t$. But the number of species depends on two things: $\delta_t$, and how far the population has diverged. The second changes during a run. A threshold that gives a handful of species early on may later give dozens, when genomes have accumulated many disjoint genes, or one species that holds everything.

Stanley and Miikkulainen (2004, §3.3) noted that the problem of choosing $\delta_t$ can be avoided by making it dynamic. Given a target number of species, raise $\delta_t$ when there are too many and lower it when there are too few. In their robot-duel experiments the target was 10 species, and $\delta_t$ started at 3.0. It moved by 0.3 in the corresponding direction whenever the count was above or below 10 (Stanley and Miikkulainen, 2004, Appendix A). Gauci and Stanley (2007) used the same kind of scheme for HyperNEAT, with a starting threshold of 6.0, an adjustment of 0.3 and a target of eight species.

Library implementations made this optional. In neat-python, for example, the compatibility threshold is fixed by default. Since version 2.1, setting `target_num_species` makes the threshold adjust after each generation toward that number of species. It moves by `threshold_adjust_rate` (default 0.1) within the bounds `threshold_min` and `threshold_max` (defaults 0.1 and 100.0) (neat-python documentation).

Its other defaults show the same rules as the paper under different names:

- `max_stagnation` defaults to 15 generations;
- elitism within species and protection of the best species from stagnation (`elitism`, `species_elitism`) both default to 0;
- `survival_threshold` lets the top 20% of each species reproduce.

A dynamic threshold does not guarantee a stable count. The course's [[coevolving-soft-robots-with-neat|soft-robot project]] steered its threshold toward a target of six species. The count still swung between 1 and 29 over its final run. The project's report reads this as a control problem, with an adjustment too gentle to stop fragmentation and an emergency reduction that overshot.

All of this is mechanism. The experiment below measures how much it matters on XOR.

## Experiment: speciation on and off, and the threshold, on XOR

XOR is the paper's first test of NEAT: two inputs, a bias input and one output. Runs start from networks with no hidden neurons, so a solution requires growing at least one (Stanley and Miikkulainen, 2002, §4.2).

The script `tools/experiments/evolution/speciation.py` runs the NEAT implementation in `neat.py`, with the paper's parameters for this task as defaults. It runs eight conditions, 30 seeded runs each, with a limit of 1,000 generations (150,000 evaluations). Fitness is the paper's $(4 - \sum \lvert \text{error} \rvert)^2$. A network counts as a solution when all four outputs fall on the correct side of 0.5. The conditions that need explaining are these:

- "No speciation" puts every genome in one species, so there is no fitness sharing. The species-champion and stagnation rules still apply.
- "Random start" begins each genome with 1 to 10 hidden neurons and random links, as in the paper's nonspeciated ablation.
- The dynamic condition starts at $\delta_t = 3.0$ and moves it by 0.3 toward 10 species after each generation, the 2004 scheme.

**Example (hidden neurons without speciation).** Without speciation, starting from minimal networks, the share of the population carrying a hidden neuron after 20 generations is not much more than 3%, the rate at which add-node mutations happen to offspring in every condition. The measured median was 0.04, against 0.93 with speciation at the paper's threshold. The section after the table gives the reason.

Evaluations, generations and the winner's hidden neurons are medians over the solved runs, with the interquartile range in brackets, rounded:

| Condition | Solved | Evaluations | Generations | Hidden neurons in winner | Species at generation 20 | Most species in a run |
|---|---|---|---|---|---|---|
| $\delta_t = 1.0$ | 30/30 | 4,587 [2,816, 8,709] | 31 [19, 58] | 2.5 [1.25, 3] | 119.5 | 123 |
| $\delta_t = 2.0$ | 29/30 | 14,609 [9,000, 22,955] | 98 [60, 154] | 5 [4, 6] | 77 | 94.5 |
| $\delta_t = 3.0$ (paper) | 30/30 | 8,348 [3,657, 14,587] | 56 [25, 97.5] | 4 [2, 4] | 16 | 21.5 |
| $\delta_t = 4.0$ | 28/30 | 12,311 [8,057, 22,332] | 82.5 [54.5, 149] | 4 [3, 8] | 6 | 13.5 |
| $\delta_t = 6.0$ | 26/30 | 23,804 [12,121, 45,994] | 159.5 [81.5, 307] | 4 [2, 7] | 1 | 6 |
| Dynamic, target 10 | 30/30 | 10,895 [7,357, 14,743] | 73.5 [50, 99] | 4 [3, 4.75] | 10 | 19 |
| No speciation | 12/30 | 24,523 [9,759, 47,401] | 163.5 [65, 317] | 3 [1, 7.25] | 1 | 1 |
| No speciation, random start | 29/30 | 1,367 [719, 9,168] | 10 [5, 62] | 9 [6, 10] | 1 | 1 |

Species counts are medians over the runs still going at that generation. "Most species in a run" is the median over runs of each run's maximum.

### Without speciation, new structure disappears

The clearest effect is the one speciation exists to prevent. Without it, starting from minimal networks, only 12 of 30 runs solved XOR within 1,000 generations.

The share of genomes carrying at least one hidden neuron shows why. Its median over the runs was 0.04 at generation 5, 0.05 at generation 10, 0.04 at generation 20, and still only 0.15 at generation 100. Add-node mutations kept happening, at a rate of 3% per offspring, but their products were not kept. With speciation at the paper's threshold, the same share was 0.44 at generation 5, 0.83 at generation 10 and 0.93 at generation 20.

{{figure: hidden-share.svg | Share of the population carrying at least one hidden neuron, median over the runs still going at each generation. With speciation at the paper's threshold, networks with hidden neurons make up most of the population by generation 10. Notice the flat line without speciation: the share stays near the 3% add-node mutation rate for the first 20 generations and is still only 0.15 at generation 100. With a threshold of 6.0 it stays there until about generation 25, when genomes have diverged enough for new species to form.}}

The low, nearly flat line without speciation is the arithmetic of the add-node mutation:

- every generation, about 3% of offspring receive a new hidden neuron;
- splitting one connection costs fitness, as the minimal OR network's drop from 8.87 to 6.21 showed;
- with a single species, only the top 20% of the whole population reproduce, and a network that much worse than the median is rarely among them.

So each generation's new hidden neurons are mostly gone in the next, and the share hovers around the rate at which they are created.

### The threshold

A threshold set too high has the same effect more slowly. At $\delta_t = 6.0$ the median number of species was 1 until generation 20, with the hidden-neuron share stuck at 0.05. Protection arrived only when genomes had diverged enough to exceed the threshold, and 4 of 30 runs failed. At $\delta_t = 4.0$, 2 runs failed.

Lower thresholds made many species. At $\delta_t = 1.0$, a single excess gene gives $\delta = 1.0$ when $N = 1$, which is not below the threshold. So almost every distinct topology was its own species, about 120 species in a population of 150 by generation 20. That setting was nonetheless the fastest of the speciated conditions on this task, with a median of 4,587 evaluations. XOR is small enough that spreading the population over many topologies costs little, and the result should not be read as a recommendation for harder problems.

How firm are these differences? Between $\delta_t$ of 1.0 and 4.0 the interquartile ranges overlap, except that those of 1.0 and 2.0 just miss each other. Only the failures stand apart: clearly without speciation (18 of 30 runs), and less so at 6.0 (4 runs) and 4.0 (2 runs), against at most 1 at the lower thresholds.

{{figure: species-count.svg | Number of species per generation for each threshold, median over the runs still going, on a log scale. Notice that each halving of the threshold multiplies the number of species: about 120 at 1.0, 77 at 2.0 and 16 at the paper's 3.0 by generation 20, against 6 at 4.0 and a single species at 6.0. The dynamic threshold overshoots to 15 at generation 10 and then holds near its target of 10.}}

The dynamic threshold did what it was designed to do. The median number of species was 11.5 at generation 5 and 15 at generation 10. From generation 20 onward it held at about 10, while $\delta_t$ itself wandered: 2.1 at generation 5, 5.7 at generation 20 and 3.7 at generation 100. It solved all 30 runs with a median of 10,895 evaluations, close to the fixed paper setting.

### Inside one run

Medians hide how species come and go. The first run of the paper's setting (seed 0) took 113 generations. It made 156 species in all and never held more than 22 at once.

{{figure: species-stacked.svg | Above, the size of every species in one XOR run (seed 0, threshold 3.0), stacked so that the total is always the population of 150; the six longest-lived species are colored and the rest are gray. Below, the number of species. The founding species (blue) holds the whole population for the first few generations and shrinks as new topologies split off. Notice the three collapses: at (a) and (b) the count drops to 1 and 3 species, and at (c) to 2; the article explains each.}}

The founding species holds the whole population at first, because every genome starts with the same three genes. New species form once mutations accumulate enough differences. With $N = 1$ and the strict comparison of `neat.py`, a genome with $u$ unshared (excess or disjoint) genes is outside a representative's species exactly when $u + 0.4\,\overline{W} \ge 3.0$. Three unshared genes are enough on their own. Fewer need drifted weights as well, which is possible because `neat.py` does not clamp weights by default: two need the matching weights to differ by at least 2.5 on average ($2 + 0.4 \times 2.5 = 3.0$), one needs 5, and none needs 7.5. If $\delta = \delta_t$ counts as compatible, each of these bounds must be exceeded rather than met.

From generation 18 to 45 the count stays between 16 and 22 species of a handful of members each. That is what explicit fitness sharing produces when the species' mean fitnesses are similar. They were similar because the best network in every one of generations 10 to 45 scored within 0.01 of 9, the plateau described in [[neat-augmenting-topologies|the NEAT article]]. At generation 45, 18 of the 21 species allowed to reproduce had a mean fitness between 7 and 9.

The three collapses have two different causes, which Part 3 of `speciation_worked.py` traces generation by generation. At (c), generation 100, the population had gone more than 20 generations without improving its best fitness. So the rule from the paper's footnote let only the top two species reproduce.

The collapses at (a) and (b) are not a rule of the algorithm at all. They are a side effect of the normalization in $\delta$ as this implementation applies it, with $N = 1$ exactly when both genomes have fewer than 20 genes. In both, the representative of the first species in the list had grown to 20 connection genes. At that size the small-genome exception no longer applies. $N$ becomes 20 instead of 1, and the structural terms of every distance to that representative shrink twentyfold:

- at generation 46, a genome of 7 genes compared with it had $\delta = 2.10$, where the same comparison with $N = 1$ gives 22.05;
- at generation 55, a genome of 13 genes had 1.35 instead of 9.90.

Since the first species is tried first, nearly every genome of the new generation fell into it. The paper says only that $N$ can be set to 1 for small genomes. Applied as a hard cutoff, as here, that option makes $\delta$ jump at 20 genes. Implementations that divide by the genome size throughout, or never do, avoid the discontinuity. Whether a given implementation shows these collapses depends on that choice.

### The random start

The random-start condition was by far the fastest, with a median of 1,367 evaluations. Among 150 random networks with up to ten hidden neurons, some already compute or nearly compute XOR. Its winners carried a median of 9 hidden neurons, against 4 with speciation from minimal networks. So it bought speed with networks more than twice as large. The paper's random-start ablation, on the harder pole-balancing task, was 7 times slower than full NEAT (Stanley and Miikkulainen, 2002, §5.4).

This is the article's own observation on one easy task. XOR rewards guessing a working network. It does not show the cost that the paper measured, of searching in more dimensions than necessary. The paper also reports a mean of 4,755 evaluations for full NEAT on XOR over 100 runs (Stanley and Miikkulainen, 2002, §4.2), fewer than the median of 8,348 here. [[neat-augmenting-topologies|The NEAT article]] reproduces that experiment with the same implementation, which has to fill in details the paper leaves open.

## Limits

Speciation in NEAT measures similarity of genomes, not of behavior. Two networks with different histories can compute nearly the same function and be placed in different species. Two with shared history can behave very differently. Novelty-based methods, described in [[map-elites-and-novelty-search|MAP-Elites and novelty search]], measure diversity in behavior instead.

The threshold, coefficients and stagnation limits interact with the population size and the task. The published values were chosen for particular experiments. A dynamic threshold replaces the choice of $\delta_t$ with the choice of a target count. And speciation is only one of NEAT's components. The paper's ablations show that it pays off together with growth from minimal networks and historical markings, not on its own.

## What we have learned

Speciation protects new structure by changing what it competes against. The compatibility distance counts unshared history and weight drift, so genomes A and B, with five unshared genes, sit 5.133 apart. Each new genome joins the first species whose representative is within $\delta_t$. Explicit fitness sharing then gives each species offspring in proportion to its mean fitness, which is how a lone network in the population of 10 earned more than two offspring. On XOR, switching speciation off left the share of networks with a hidden neuron near the 3% mutation rate, and only 12 of 30 runs solved the task. The threshold matters too: too high, and protection arrives late. A dynamic threshold trades that choice for a target count.

Throughout this unit, NEAT's genome has listed every connection of the network explicitly, one gene per connection. That works for networks of a few dozen connections. [[cppns-and-hyperneat|CPPNs and HyperNEAT]] show how a small evolved network can instead describe the pattern of connections of a much larger one, with regularities such as symmetry and repetition built in.

## References

- Gauci, J., and Stanley, K. O. (2007). Generating large-scale neural networks through discovering geometric regularities. In *Proceedings of the 9th Annual Conference on Genetic and Evolutionary Computation (GECCO 2007)*, 997–1004. ACM.
- Goldberg, D. E., and Richardson, J. (1987). Genetic algorithms with sharing for multimodal function optimization. In *Proceedings of the Second International Conference on Genetic Algorithms and Their Application*, 41–49.
- neat-python documentation. Configuration file description. https://neat-python.readthedocs.io/en/latest/config_file.html (accessed November 2026).
- Stanley, K. O. (2007). Compositional pattern producing networks: A novel abstraction of development. *Genetic Programming and Evolvable Machines*, 8(2), 131–162.
- Stanley, K. O., and Miikkulainen, R. (2002). Evolving neural networks through augmenting topologies. *Evolutionary Computation*, 10(2), 99–127.
- Stanley, K. O., and Miikkulainen, R. (2004). Competitive coevolution through evolutionary complexification. *Journal of Artificial Intelligence Research*, 21, 63–100.
