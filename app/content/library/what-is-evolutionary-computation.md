---
title: The Evolutionary Algorithm Loop
summary: What an evolutionary algorithm is. The three kinds of problem it can be applied to, the general scheme of representation, population, parent selection, recombination, mutation, survivor selection and termination, a complete run traced by hand on OneMax, what the loop costs compared with simpler methods, and where it is and is not the right tool.
tags: evolutionary computation, foundations, evolutionary algorithms, optimization, search
parent: evolutionary-computing-foundations
---

An evolutionary algorithm (EA) is an optimizer for problems whose candidates can be scored but not solved for. It repeats parent selection, recombination, mutation and survivor selection over a population (Eiben and Smith, 2015, ch. 3). Selection only chooses among existing candidates and variation is the only source of new ones, so neither works alone. A hand-traced run on 8-bit OneMax (population 4, seed 4) took 20 evaluations. On 50-bit OneMax, in 30 seeded runs with a budget of 100,000 evaluations, random search never succeeded. The $(1+1)$ EA took a median of 411 evaluations, a population EA with $\mu = \lambda = 20$ took 650, and a bit-by-bit method exactly 51. EAs suit black-box, multimodal and structured problems, not ones with exact algorithms or cheap gradients.

Suppose a candidate solution can be scored but not solved for. An engineer can simulate the drag of a wing shape but has no formula that returns the best shape. A scheduler can count the clashes in a timetable but cannot write down the clash-free timetable directly. In both cases the only available operation is to propose a candidate and measure how good it is. How can a method make steady progress with nothing more than that?

An **evolutionary algorithm** (EA) is one answer. It organizes proposing and measuring into a loop modeled loosely on natural evolution. Keep a population of candidates, let the better ones produce variants of themselves, and let the variants compete with their parents for a place in the next population. Repeated for enough generations, the population tends to move toward better candidates.

This article takes that loop apart and puts it back together. First we sort problems into three kinds and see which kind an EA addresses. Then we go through the general scheme of Eiben and Smith (2015, ch. 3) one step at a time. Next we trace a complete run by hand on a problem small enough to check every number, starting with what each operator does on average. Then we measure what the loop costs against simpler methods on a problem whose answer is known. Finally we ask where the method is the right tool and where it is not.

The vocabulary defined here (genotype, fitness function, parent and survivor selection, recombination, mutation, selection pressure) is used throughout the rest of the course, and later articles build on it. The different families of EA, and how they arose, are the subject of the [[history-of-evolutionary-computation|history of evolutionary computation]]. The biology behind the metaphor is covered in [[natural-selection-for-computer-scientists|natural selection for computer scientists]].

## Three kinds of problem

Before building an optimizer, it helps to be clear about what an optimization problem is. Eiben and Smith (2015, ch. 1) classify problems by viewing a system as a black box with three parts: an **input**, a **model** that transforms it, and an **output**. A problem arises when one of the three is unknown.

- **Optimization.** The model is known, and so is the desired output or a measure of how good an output is. The task is to find the input that produces the best output. Designing a wing shape for a known flow simulator, or a timetable for a known set of constraints, is an optimization problem.
- **Modeling** (system identification). Inputs and their corresponding outputs are known, and the model that connects them is sought. Fitting a formula to measured data, as in [[symbolic-regression|symbolic regression]], is a modeling problem. So is learning a classifier from labeled examples.
- **Simulation.** The model and the inputs are known, and the task is to compute the outputs. Often the point is to ask what would happen under conditions that have not been observed.

The classification matters because an EA is, at heart, an optimizer.

**Example (an optimizer on a modeling problem).** An EA applies to a modeling problem by recasting it as optimization over candidate models. [[genetic-programming|Genetic programming]] uses an EA to fit formulas to data, which is a modeling problem, although an EA is an optimizer. A modeling problem becomes an optimization problem once the candidate models are treated as the inputs. The error on the known examples is then the quantity to minimize. That is exactly how genetic programming fits formulas to data. Simulation is different. There an evolutionary process can itself be the model being run, as in studies of artificial life, where the interest lies in what evolves rather than in a single best answer.

## The general scheme

So an EA searches for the best input to a known model. Most EAs, whatever their family, do it with the same scheme (Eiben and Smith, 2015, ch. 3):

1. **Initialize** a population of candidate solutions, usually at random.
2. **Evaluate** each candidate.
3. **Repeat** until a termination condition holds:
    1. **Select parents** from the population.
    2. **Recombine** pairs of parents to produce offspring.
    3. **Mutate** the offspring.
    4. **Evaluate** the offspring.
    5. **Select survivors** from parents and offspring to form the next population.

Two forces drive the loop. **Variation** (recombination and mutation) creates new candidates and so maintains diversity. **Selection** (of parents and of survivors) favors the better candidates and so pushes quality upward.

{{figure: loop.svg | The general scheme as a cycle. The population is evaluated, parents are selected from it, recombined and mutated into λ offspring, the offspring are evaluated, and survivor selection forms the next population of μ, drawing on the parents too in the (μ + λ) scheme. Notice that the two selection steps (blue outlines) only choose among existing candidates, and the two variation steps (orange outlines) are the only places where new candidates appear.}}

**Example (each half alone).** Neither half works alone. Suppose first that recombination and mutation are switched off and the loop runs with selection alone, and then that variation is kept but selection is made at random. Selection without variation can only pick among what already exists: with a survivor selection that keeps the best, the population fills with copies of its best initial members and then stops changing. Variation without selection is a blind random walk. The population wanders through the search space with no bias toward better candidates, so it finds good ones only by chance. It shares that weakness with random search, but its candidates are not even independent draws, since each is a small change to an existing one.

The two kinds of step pull in opposite directions, which is why their balance is the main tuning question in every EA. Selection concentrates the population on what it already does well. In doing so it removes the differences that variation needs. Variation spreads the population out again, and in doing so it mostly produces candidates that are worse than their parents. The sections below take the parts of the scheme one at a time. The traced run after them shows how they interact.

### Representation

A candidate solution exists at two levels. The **phenotype** is the solution itself: a wing shape, a timetable, a program. The **genotype** is its encoding inside the algorithm: a string of bits, a vector of real numbers, a permutation, or a tree. Choosing the representation means choosing the genotype space and the mapping from genotype to phenotype.

It is often the most consequential design decision, because the variation operators act on genotypes. A mutation that changes one bit should usually change the phenotype only a little; when it does not, search becomes erratic. [[binary-encoding-and-gray-codes|Binary encoding and Gray codes]] gives a concrete case.

### Evaluation function

The **evaluation function**, or **fitness function**, assigns each genotype a measure of quality. Together with the representation, it is the channel through which the problem enters the algorithm. In practice it is also where most of the computing time goes, since each evaluation may involve running a simulation or a physical experiment.

### Population

The **population** is a multiset of genotypes: the same genotype may appear more than once. Its size is usually fixed. The population, not the individual, is the unit that changes over time. Individuals are created and discarded, while the population persists and its composition shifts. Its **diversity**, the amount of difference among its members, determines how much the next round of variation has to work with.

### Parent selection

**Parent selection** chooses which individuals reproduce. It is biased toward better individuals but is usually probabilistic, so that weaker individuals keep a small chance of reproducing. That chance matters: an individual that is poor today may carry parts of a better solution, and a selection rule that always picks the best few collapses diversity quickly. **Tournament selection**, used in the example below, draws $k$ individuals at random and keeps the best of them. How strongly selection favors the best is the subject of [[selection-pressure-and-premature-convergence|selection pressure and premature convergence]].

### Variation: recombination and mutation

**Recombination**, or **crossover**, combines information from two or more parents into one or more offspring. **One-point crossover** on strings cuts both parents at the same random position and swaps the tails. Recombination can join good parts found separately by different individuals. But crossover of this kind cannot put a value at a position where no parent has it.

**Mutation** takes one individual and makes a small random change to it. **Bit-flip mutation** flips each bit independently with a small probability $p_m$. A common choice is $p_m = 1/L$ for strings of length $L$, so that one bit changes on average. Mutation is the source of new values.

Both operators are stochastic, and which one does the main work differs between EA families. [[crossover-and-mutation-operators|Crossover and mutation operators]] covers the standard operators for each representation.

### Survivor selection

**Survivor selection**, or **replacement**, decides which individuals form the next population. Unlike parent selection, it is often deterministic. Two common rules come from evolution strategies (Beyer and Schwefel, 2002).

- In **$(\mu + \lambda)$ selection**, the $\mu$ parents and $\lambda$ offspring are pooled and the best $\mu$ survive. The best individual found so far is never lost.
- In **$(\mu, \lambda)$ selection**, the parents are discarded and the best $\mu$ of the $\lambda$ offspring survive. This lets the population leave a region it has stalled in.

The trade-off is examined in [[mu-lambda-selection-and-self-adaptation|$(\mu,\lambda)$ selection and self-adaptation]].

### Termination

An EA has no natural stopping point, because it cannot in general recognize the optimum. Common stopping rules are these:

- a known optimal fitness is reached;
- a budget of evaluations or time is spent;
- fitness has not improved for some number of generations;
- diversity has fallen so far that variation produces nothing new.

## A run traced by hand

Descriptions of operators are easy to agree with and hard to picture. To see them work, we need a problem small enough to follow every step.

**OneMax** is the simplest test problem for binary EAs. The genotype is a string of $L$ bits, and the fitness is the number of ones. The optimum, the all-ones string, is known in advance, so the progress of a run is easy to read. Take $L = 8$, a population of $\mu = 4$, and the following settings:

- **Parent selection:** binary tournament ($k = 2$), drawing with replacement.
- **Recombination:** one-point crossover on every pair of parents.
- **Mutation:** bit-flip with $p_m = 1/8$.
- **Survivor selection:** $(\mu + \lambda)$ with $\lambda = 4$; ties are broken in favor of parents.

Bit positions are numbered 1 to 8 from the left. The run below is produced by the script `tools/experiments/evolution/onemax_loop.py` in the site repository, with seed 4. The initial population, drawn at random:

| Individual | Genotype | Fitness |
|---|---|---|
| A | 01011000 | 3 |
| B | 01100110 | 4 |
| C | 01001100 | 3 |
| D | 11101100 | 5 |

### What the operators will do, on average

One run is a string of random choices. Before following them, it helps to compute what the operators do to this population in expectation, so that the run can be compared with something. Each figure below is exact and comes from the script `tools/experiments/evolution/loop_arithmetic.py`.

**Selection.** A binary tournament draws two individuals uniformly with replacement, so there are $4 \times 4 = 16$ equally likely ordered draws. It keeps the fitter one (the first drawn, on a tie). Counting draws gives each individual's chance of winning:

- **D**, the best, wins every draw that contains it. The draws that miss D are the $3 \times 3 = 9$ draws from A, B and C, so D wins with probability $1 - 9/16 = 7/16$.
- **B** wins when D is absent and B is present. That is the 9 draws from A, B and C minus the 4 draws from A and C alone, so $5/16$.
- **A and C** split the remaining $4/16$ equally, $1/8$ each.

One generation runs four tournaments, two for each of the two crossovers that make the four children. So the expected number of times each individual is chosen as a parent is four times its probability of winning:

| Individual | Fitness | Tournament: P(win); times chosen | Fitness-proportional: $f_i / \sum f$; times chosen |
|---|---|---|---|
| A | 3 | 1/8; 0.50 | 3/15; 0.80 |
| B | 4 | 5/16; 1.25 | 4/15; 1.07 |
| C | 3 | 1/8; 0.50 | 3/15; 0.80 |
| D | 5 | 7/16; 1.75 | 5/15; 1.33 |

The "times chosen" columns are expected values over the four draws of one generation, rounded to two decimals.

The tournament gives the best individual three and a half times as many expected offspring as the worst ones. The fitness-proportional rule of the classical [[genetic-algorithms|genetic algorithm]] gives it only $5/3$ times as many, since it compares fitness values rather than ranks. This ratio is one way of measuring **selection pressure**. A stronger pressure climbs faster and loses diversity faster, and the trace below shows both.

**Mutation.** With $p_m = 1/8$ on 8 bits, the number of flipped bits follows a [[binomial-distribution|binomial distribution]] with mean $8 \times 1/8 = 1$.

**Example (children with no flip).** About a third of the children come out of mutation with no flip at all, although each child gets one flip on average. A child is left unchanged with probability $(7/8)^8 = 0.344$. It has exactly one bit flipped with probability $8 \cdot (1/8)(7/8)^7 = 0.393$, and exactly two with probability $\binom{8}{2} (1/8)^2 (7/8)^6 = 0.196$. That leaves $1 - 0.344 - 0.393 - 0.196 = 0.067$ for three or more (each rounded to three decimals). "One flip on average" hides a wide spread. The same holds for long strings: with $p_m = 1/L$, the probability of no flip is $(1 - 1/L)^L$, which tends to $1/e \approx 0.368$ as $L$ grows (0.364 for $L = 50$).

**Crossover.** One-point crossover of two parents can only produce something new where the parents differ, and only when the cut separates two such positions. D (11101100) and C (01001100) differ only at positions 1 and 3. A cut after bit 1 or bit 2 separates them. A cut after bit 3 or later, five of the seven possible cuts, returns two exact copies of the parents. Crossover between similar parents is mostly a copying operation, which is why it loses its power as a population converges.

### The run

Now the random choices. The averages above say D should be chosen most often and A and C least, and that many children will be copies.

**Generation 1.** The first tournament draws B and D and picks D (fitness 5). The second draws C and A, a tie at 3, and picks C. One-point crossover cuts after bit 7, one of the five cuts that change nothing for this pair: the children are copies of their parents, 11101100 and 01001100. Mutation leaves the first unchanged and flips bits 7 and 8 of the second, giving 01001111, fitness 5.

The next two tournaments pick D and B. Crossover after bit 6 gives 11101110 (D's first six bits, B's last two) and 01100100. Mutation leaves the first alone, at fitness 6, and flips bits 3 and 4 of the second, giving 01010100, fitness 3.

The pool now holds the four parents (3, 4, 3, 5) and four children (5, 5, 6, 3). Keeping the best four gives 11101110 (6), 11101100 (5, parent D), 11101100 (5, D's unchanged copy), and 01001111 (5). Mean fitness has risen from 3.75 to 5.25, and the population already holds two identical genotypes.

**Generation 2.** Three of the four parents chosen are copies of 11101100, and the first pair crosses one copy with another, which changes nothing. The children score 5, 5, 3 and 5, none better than the current survivors. So $(\mu + \lambda)$ selection keeps the population exactly as it was. A generation can pass with no progress at all.

**Generation 3.** Mutation flips bit 4 of a copy of 11101100, giving 11111100 (6). Crossover of 11101110 with 01001111, followed by a single flip, produces 10101111 (6). The survivors are 11101110, 10101111, 11111100 (all 6) and 11101100 (5).

**Generation 4.** A tournament picks 11111100 and another picks 10101111. Crossover after bit 5 takes the first five bits of one and the last three of the other: 11111 from 11111100 and 111 from 10101111. The child is 11111111, and mutation leaves it alone. The optimum has been found.

| Generation | Best | Mean | Evaluations so far |
|---|---|---|---|
| 0 | 5 | 3.75 | 4 |
| 1 | 6 | 5.25 | 8 |
| 2 | 6 | 5.25 | 12 |
| 3 | 6 | 5.75 | 16 |
| 4 | 8 | 6.75 | 20 |

{{figure: trace-populations.svg | The four strings of the population after each generation of the traced run, ones filled, zeros dark, fitness at the right of each row. Follow the crosses under the columns: each marks a position where no string has a one, so that crossover alone could never fix it. That is position 8 in generation 0, position 4 in generation 1 after A was eliminated, and position 4 again in generation 2. By generation 3 every column holds a one somewhere, and generation 4 assembles them into 11111111.}}

### What the run shows

The four tournaments of generation 1 were won by D twice, and by C and B once each, against expected counts of 1.75 for D, 1.25 for B and 0.5 each for A and C. The run then went the way the averages point: D's genes spread through the population, and A's left it.

Each part of the scheme shows up in this short run.

- **Selection** let the fitter strings reproduce more often and kept the population from losing ground.
- **Mutation** supplied ones that the population lacked. No initial string had a one in position 8 until mutation created one in generation 1. The one in position 4 of 11111100 also came from mutation, after A, the only initial string with a one there, had been eliminated.
- **Recombination** joined two partial solutions into one that was right everywhere: a string that was right in its first five positions and a string that was right in its last three.

The run also shows the loss of diversity that selection causes. By generation 1 the population already contained duplicates, and generation 2 produced nothing usable.

**Example (random search on the same problem).** A random search needs 256 evaluations on average to hit the all-ones string among the $2^8 = 256$ strings of 8 bits, against the 20 this run used. Each uniform draw succeeds with probability $1/256$, and the mean number of independent draws up to the first success is the reciprocal of that probability. Twenty evaluations looks like a large saving. One lucky run proves nothing, however, and the next section measures the loop properly.

## What the loop costs

A proper measurement shows that the loop is far more efficient than random search, and also that it is not the cheapest method on this problem. The script `tools/experiments/evolution/onemax_loop.py` runs four methods on OneMax with $L = 50$, thirty times each with seeds 1000 to 1029. It records the number of evaluations needed to reach the all-ones string, with a budget of 100,000 evaluations:

- **Random search** draws strings uniformly.
- **The $(1+1)$ EA** keeps a single string, mutates it with $p_m = 1/L$, and keeps the child if it is at least as good.
- **A population EA** uses the scheme of the hand-traced run with $\mu = \lambda = 20$.
- **A bit-by-bit method** flips each position once, in order, and keeps the flip if fitness rises.

**Example (the population is not the faster method).** The population EA, with crossover and twenty individuals, did not need fewer evaluations than the single-string $(1+1)$ EA: it needed a median of 650 against 411. The table gives the full order, and the two subsections after it explain the result.

| Method | Runs solved | Evaluations, median | Interquartile range |
|---|---|---|---|
| Random search | 0 of 30 | (best fitness 40 of 50) | (best 39 to 41) |
| $(1+1)$ EA | 30 of 30 | 411 | 385 to 501 |
| Population EA | 30 of 30 | 650 | 600 to 700 |
| Bit-by-bit | 30 of 30 | 51 | 51 to 51 |

{{figure: cost-curves.svg | Best fitness found so far against the number of evaluations, on a logarithmic axis, for the four methods on 50-bit OneMax: the median of 30 runs as a line and the interquartile range as a shaded band. Notice that random search flattens out in the high 30s. The (1+1) EA climbs quickly at first and slowly at the end, the population EA follows the same shape later, and the bit-by-bit method rises in a straight run to 50 after 51 evaluations.}}

### Where the evaluations go

The curves show where each method spends its evaluations.

**Random search.** A random string has about 25 ones, with a standard deviation of $\sqrt{50 \cdot \tfrac14} \approx 3.5$. The best of $m$ independent strings creeps up only slowly with $m$: the median best was 31 after 20 draws, 36 after 1,000 and 37 after 1,500. It never comes close. The chance that a random 50-bit string is all ones is $2^{-50}$, and after 100,000 draws the best string found typically has 40 ones.

**The $(1+1)$ EA.** It reached a median of 42 after 100 evaluations, 47 after 200 and 49 after 400. Its last few ones cost the most. Once only $i$ zeros remain, a mutation improves the string only if it flips more of those $i$ zeros than it flips ones. The simplest way to do that is to flip exactly one of the $i$ zeros and none of the other $L - 1$ bits, which has probability

$$i \cdot \frac{1}{L} \left(1 - \frac{1}{L}\right)^{L-1} \ge \frac{i}{eL}$$

per evaluation. The inequality is $(1 - 1/L)^{L-1} \ge 1/e$. For $L = 1$ the left side is 1. For $L \ge 2$ it holds because $\ln\bigl(1 + \tfrac{1}{L-1}\bigr) \le \tfrac{1}{L-1}$, so $(L-1) \ln\bigl(1 - \tfrac{1}{L}\bigr) = -(L-1) \ln\bigl(1 + \tfrac{1}{L-1}\bigr) \ge -1$. For $L = 50$ and $i = 1$ the bound is $1/(50e) \approx 0.0074$, so the expected wait for the last zero is at most $50e \approx 136$ evaluations. The experiment section of the [[fitness-landscapes|fitness landscapes]] article sums these waits over $i$ and obtains the bound $e L H_L \approx e L \ln L$ on the expected run time, where $H_L$ is the $L$-th harmonic number.

That estimate has the right order of growth, which is known exactly. Droste, Jansen, and Wegener (2002) proved that the $(1+1)$ EA needs $\Theta(L \log L)$ evaluations in expectation on OneMax, and on every linear function of the bits whose weights are all non-zero. The logarithmic factor comes from the end of the run, when only a few zeros remain and a random mutation rarely hits one of them.

**The population EA.** It follows the same shape, shifted to the right. It evaluates 20 children per generation, and early on most of them duplicate progress another child has already made.

### Two warnings

Both evolutionary methods solve every run in a few hundred evaluations, where random search fails. But two results in the table are warnings.

First, the population EA, with its crossover and its twenty individuals, needed more evaluations than the single-string $(1+1)$ EA. A population costs evaluations every generation, and on a problem this simple the extra exploration it buys is not needed.

Second, the bit-by-bit method needed exactly $L + 1 = 51$ evaluations every time, about an eighth of the EA's cost. It exploits a fact that the EA ignores: in OneMax every bit contributes to fitness independently of every other. When a problem has structure of that kind, a method designed to use it will beat a general-purpose search.

## Where an EA is the right tool

If a simple method can beat an EA on OneMax, when is the EA worth using? The scheme asks very little of the problem: a representation that variation operators can act on, and an evaluation function. Nothing in it uses derivatives, convexity, or a closed-form model. That makes EAs suited to problems where those are unavailable:

- **Black-box evaluation.** The quality of a candidate is known only by computing it, through a simulation, a physical experiment, or a game played against an opponent. The first evolution strategies optimized physical shapes in air flow this way (Beyer and Schwefel, 2002).
- **Many local optima.** A method that only moves uphill from one point, such as [[hill-climbing|hill climbing]], stops at the first peak it reaches, as [[k-means|k-means]] stops at a local minimum of its objective. A population spread over the search space, together with recombination, can reach regions a single trajectory would not. [[fitness-landscapes|Fitness landscapes]] makes this picture precise and shows its limits.
- **Structured or mixed search spaces.** Programs, neural network topologies, schedules and circuit layouts have no natural gradient. Representations and operators can be designed for them, as in [[genetic-programming|genetic programming]] and [[neuroevolution|neuroevolution]].
- **Several objectives at once.** A population can hold many trade-offs between conflicting goals in a single run. That is the basis of [[multi-objective-evolutionary-algorithms|multi-objective evolutionary algorithms]].
- **Noisy or changing evaluations.** Selection compares many individuals over many generations, so moderate measurement noise weakens selection without removing it. Noise lowers the share of each selected advantage that is passed on. In the noisy OneMax experiment of [[natural-selection-for-computer-scientists|natural selection for computer scientists]], the response to selection stayed positive in every run even when four fifths of the measured variance was noise. Stronger noise calls for countermeasures such as repeated evaluation. Under $(\mu + \lambda)$ selection in particular, a survivor keeps a score that one lucky measurement overestimated, unless it is evaluated again. Jin and Branke (2005) survey methods for noisy evaluations and for optima that move during a run.

## Where it is not

The same generality is the method's weakness. An EA does not use what is known about a problem unless that knowledge is built into its representation and operators. Several situations call for something else:

- **An efficient exact algorithm exists.** Shortest paths, minimum spanning trees, sorting and linear programs have algorithms that are both faster and guaranteed correct.
- **The objective is smooth and its gradient is cheap.** Gradient-based methods use far more information per evaluation. That is why neural networks are usually trained by backpropagation rather than evolved.
- **Evaluations are very expensive.** A typical EA run uses thousands of evaluations or more. When each one takes hours, methods designed to make the most of a few evaluations, such as surrogate-model and Bayesian optimization, are usually a better start.
- **A guarantee is required.** An EA does not certify that its answer is optimal, or even how far from optimal it is. Its results are also random: a single run is an anecdote, and a fair comparison needs many seeded runs, as in the table above.
- **The structure is known and exploitable.** The bit-by-bit result above is the general case in miniature.

Behind these cautions lies a formal result. Wolpert and Macready (1997) proved that, averaged over all possible objective functions, every search algorithm performs equally well. An EA can only outperform random search, or any other method, on a class of problems whose structure suits it. The [[no-free-lunch-theorems|no free lunch theorems]] article states the results and what they do and do not imply.

## What we have learned

An evolutionary algorithm is a loop of selection and variation over a population. Selection only chooses among existing candidates, and variation is the only source of new ones, so each needs the other. The hand-traced run showed every part at work: tournaments favoring the fitter strings, mutation restoring values the population had lost, crossover assembling two partial solutions into the optimum, and duplicates appearing after a single generation. The 50-bit measurements put the method in its place. It beats random search by a wide margin, but it loses to a simpler single-string EA on an easy problem and to any method that exploits the problem's structure.

A single scheme covers every EA, yet the field speaks of genetic algorithms, evolution strategies, evolutionary programming and genetic programming as if they were different things. The reason is historical. The next article, the [[history-of-evolutionary-computation|history of evolutionary computation]], shows that the loop was invented several times, each time as the answer to a different problem, and that each family's customary representation and operators follow from the problem it started with.

## References

- Beyer, H.-G., and Schwefel, H.-P. (2002). Evolution strategies: A comprehensive introduction. *Natural Computing*, 1(1), 3–52.
- Droste, S., Jansen, T., and Wegener, I. (2002). On the analysis of the (1+1) evolutionary algorithm. *Theoretical Computer Science*, 276(1–2), 51–81.
- Eiben, A. E., and Smith, J. E. (2015). *Introduction to Evolutionary Computing*, 2nd ed., chapters 1 and 3. Springer.
- Jin, Y., and Branke, J. (2005). Evolutionary optimization in uncertain environments: A survey. *IEEE Transactions on Evolutionary Computation*, 9(3), 303–317.
- Wolpert, D. H., and Macready, W. G. (1997). No free lunch theorems for optimization. *IEEE Transactions on Evolutionary Computation*, 1(1), 67–82.
