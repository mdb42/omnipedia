---
title: Master-Slave Parallel Evaluation
summary: Speeding up an evolutionary algorithm by farming out fitness evaluations to worker processors while one master runs selection and variation. Parallel implementation versus parallel model, synchronous and asynchronous schemes, Cantú-Paz's model of the optimal number of slaves, Amdahl's law, uneven evaluation times, and a measured speedup on a desktop machine set against the model's prediction.
tags: evolutionary computation, parallel computing, genetic algorithms, speedup
topic: parallel-and-coevolutionary-algorithms
---

A genetic algorithm with 64 individuals evaluates each one by running a simulation that takes 20 milliseconds. Selection, crossover and mutation for the whole population take under a millisecond, so one generation costs about 1.3 seconds, nearly all of it spent waiting for fitness values. The 64 evaluations are independent of each other. Nothing about the algorithm requires them to run one after another, and a machine with 8 cores could in principle run eight at a time.

This is the idea of **master-slave parallel evaluation**. One process, the master, holds the population and performs selection and variation. The other processes, the slaves or workers, receive individuals, compute their fitness, and send the values back. It is the simplest way to parallelize an evolutionary algorithm, one of the oldest, and in many applications the most useful, because the expensive part of the algorithm is usually the fitness function. This article covers what master-slave evaluation changes and what it leaves alone, the model that predicts how many workers to use, and what happened when the scheme was measured on an ordinary desktop. The other way of parallelizing a genetic algorithm, dividing the population itself, is the subject of [[island-model-genetic-algorithms|island model genetic algorithms]].

## Parallel implementation and parallel model

Alba and Tomassini (2002), surveying parallel evolutionary algorithms, stress the difference between an algorithm's model and its parallel implementation. The **model** is the algorithm as a mathematical object: how the population is structured, which individuals selection compares, which can mate. The **implementation** is how that algorithm is mapped onto hardware. The two choices are independent, which gives four combinations:

| | Sequential implementation | Parallel implementation |
|---|---|---|
| **Panmictic model** (one population, selection sees everyone) | The ordinary [[simple-genetic-algorithm|genetic algorithm]] | Master-slave evaluation |
| **Structured model** (subpopulations or neighbourhoods) | An island or cellular model run on one processor | An island or cellular model with one processor per deme |

Master-slave evaluation, in its synchronous form, is a parallel implementation of the panmictic model. Selection still compares every member of the population, and given the same random numbers it produces exactly the same sequence of populations as the sequential algorithm. The only thing that changes is how long each generation takes. Every theoretical result about the sequential algorithm, from [[selection-pressure-and-premature-convergence|takeover times]] to population sizing, carries over unchanged. Cantú-Paz (2000, ch. 3) makes the same point: the theory of simple genetic algorithms applies directly to choosing a master-slave algorithm's search parameters.

Structured models are different. Dividing the population into islands or placing it on a grid changes which individuals compete and mate, and therefore changes the search itself, whether or not the islands run on separate processors.

## Synchronous and asynchronous schemes

The simplest master-slave algorithm is **synchronous**. Each generation, the master sends the new individuals to the slaves, waits until every fitness value has come back, and only then performs selection for the next generation. The generation boundary acts as a barrier. The algorithm is the sequential one, step for step, and the barrier is what guarantees that.

The barrier also costs time. If evaluation times vary, every slave that finishes early sits idle until the slowest one is done. Evaluation times vary often in practice: a simulation of a robot that falls over in the first second ends sooner than one of a robot that walks; a neural network with more connections takes longer to run; a program in [[genetic-programming|genetic programming]] may run to its time limit.

An **asynchronous** master-slave algorithm removes the barrier. The master keeps every slave busy. As soon as one returns a fitness value, the master inserts that individual into the population, typically by a steady-state rule such as replacing the worst member, then creates one new child by selection and variation and sends it to the now idle slave. No slave waits for any other. In his review of early parallel genetic algorithms, Cantú-Paz (2000, ch. 3) notes that asynchronous implementations without a clear separation between generations ran faster than ones in which the master waited for the slowest slaves.

The price is that the asynchronous algorithm is a different model. It is steady-state rather than generational, and the order in which individuals enter the population depends on how long their evaluations took, which depends on the hardware, the operating system's scheduling and the other load on the machine. The run is no longer reproducible from the random seed alone. Worse, when evaluation time depends on the genotype, individuals that evaluate quickly return first and reproduce first. Scott and De Jong (2015) analyzed this scheme and found that such a bias toward fast-evaluating individuals exists in some cases. Whether it matters depends on the problem. A bias toward cheap evaluations does little harm where cheap solutions are also good ones, and it works against the search where the best solutions are the expensive ones.

## Cantú-Paz's model of the optimal number of slaves

Adding slaves divides the evaluation work, but each slave also costs communication: the master must send it individuals and receive their fitness values. Cantú-Paz (2000, ch. 3) analyzed this trade-off for a synchronous algorithm with the following assumptions: the time for selection and variation is negligible, every individual takes the same time to evaluate, and every processor receives the same number of individuals. His symbols:

- $n$, the population size;
- $T_f$, the time to evaluate one individual;
- $T_c$, the time the master spends communicating with one slave in a generation;
- $P$, the number of processors. The master also evaluates a share, so there are $S = P - 1$ slaves.

Communication with the slaves costs $P\,T_c$ per generation, while every processor evaluates its $n/P$ individuals. The elapsed time of one generation is then

$$T_p = P\,T_c + \frac{n\,T_f}{P}.$$

The first term grows with $P$ and the second shrinks, so there is a best number of processors. Setting $\partial T_p / \partial P = 0$ gives

$$P^* = \sqrt{\frac{n\,T_f}{T_c}} = \sqrt{\gamma\, n}, \qquad \gamma = \frac{T_f}{T_c},$$

and the optimal number of slaves is $S^* = P^* - 1$. The ratio $\gamma$ of evaluation time to communication time does most of the work. A cheap fitness function on a slow network has small $\gamma$ and gains little from parallelism; an expensive simulation has large $\gamma$ and can use many processors.

At the optimum, the two terms of $T_p$ are equal, each $\sqrt{n\,T_f\,T_c}$. The sequential generation takes $T_s = n\,T_f$, so the best possible speedup is

$$\frac{T_s}{T_p} = \frac{n\,T_f}{2\sqrt{n\,T_f\,T_c}} = \frac{P^*}{2}.$$

At its optimal configuration, a master-slave algorithm runs at 50% efficiency (speedup divided by processors): half the time goes to communication. Cantú-Paz also derives the condition for parallelism to help at all. The parallel version is faster when $T_s / T_p > 1$, which with the smallest parallel configuration, $P = 2$, reduces to $\gamma > 4/n$. He argues too that a more detailed communication cost, with a bandwidth term proportional to the size of the message and a fixed latency per message, changes $P^*$ little in most cases, because latency dominates.

**A worked example.** With $n = 64$, $T_f = 20$ ms and $T_c = 0.04$ ms, $P^* = \sqrt{64 \times 20 / 0.04} = \sqrt{32{,}000} \approx 179$, and the best speedup is about 89. At $P = 16$ the model predicts $T_p = 16 \times 0.04 + 64 \times 20 / 16 = 0.64 + 80 = 80.6$ ms, a speedup of $1280 / 80.6 \approx 15.9$, nearly linear. With $T_f = 0.2$ ms instead, $P^* \approx 18$ and the best speedup about 9.

## Amdahl's law

Cantú-Paz's model ignores the master's own work. Amdahl (1967) argued that the part of a computation that cannot be parallelized limits the benefit of adding processors, however many there are. In its usual form, if a fraction $s$ of the sequential running time is inherently serial and the rest divides perfectly among $P$ processors, the speedup is

$$\text{speedup}(P) = \frac{1}{s + (1 - s)/P} \le \frac{1}{s}.$$

With $s = 0.05$, 16 processors give a speedup of $1/(0.05 + 0.95/16) \approx 9.1$, and no number of processors gives more than 20. In a master-slave genetic algorithm the serial part is selection, variation, bookkeeping, and the fixed cost of each round of messages, all performed by the master while the slaves wait. Amdahl's bound is reached only as $P \to \infty$; the communication term of Cantú-Paz's model makes the time per generation rise again well before that. The two views agree on the practical conclusion: master-slave evaluation pays when evaluation dominates the generation, and pays more the more it dominates.

## Measured on a desktop

The script `tools/experiments/evolution/master_slave.py` in the site repository runs a genetic algorithm on OneMax (64 bits, population 64, binary tournament, uniform crossover, bit-flip mutation at rate 1/64) whose fitness function also performs a fixed number of iterations of a pure-Python arithmetic loop. The number of iterations is calibrated so that one evaluation costs a chosen $T_f$ on one core. The workers are processes from Python's `multiprocessing` module, and each generation the master sends each worker one batch of $\lceil n/S \rceil$ individuals. Here the master only waits, so the number of workers $S$ plays the role of Cantú-Paz's $P$. The machine has an Intel Core i9-9900K with 8 cores and 16 hardware threads, and one other single-threaded job (another experiment) was running during the measurements. Times are the fastest of five repetitions.

**Communication cost.** With $T_f \approx 0$, a parallel generation took between 1.12 ms ($S = 1$) and 1.80 ms ($S = 16$). A least-squares line through the six measurements gives a fixed cost of $T_0 = 1.14$ ms per generation and $T_c = 0.045$ ms per worker. Interprocess communication on one machine is cheap. The fixed cost is not: it exceeds the 0.88 ms the whole sequential generation takes with free evaluations.

**Speedup.** With $T_f = 20.2$ ms, the measured sequential generation took 1,293 ms. The model's prediction, $T_0 + n\,T_f/S + S\,T_c$ with the measured constants, gives $S^* = 170$ and a best speedup of 79:

| Workers $S$ | Measured $T_p$ (ms) | Speedup | Model $T_p$ (ms) | Model speedup | Time per evaluation in a worker (ms) |
|---|---|---|---|---|---|
| 1 | 1,353 | 0.96 | 1,293 | 1.00 | 21.1 |
| 2 | 687 | 1.88 | 647 | 2.00 | 21.3 |
| 4 | 386 | 3.35 | 324 | 3.99 | 22.8 |
| 8 | 280 | 4.61 | 163 | 7.93 | 29.7 |
| 12 | 252 | 5.14 | 109 | 11.82 | 36.5 |
| 16 | 239 | 5.41 | 83 | 15.65 | 50.8 |

Up to four workers the model holds to within about 20% (386 ms measured against 324 ms predicted). Beyond that it fails, and the last column shows why. The model treats $T_f$ as a constant of the problem, but the time one evaluation took inside a worker rose from 21.1 ms with one worker to 29.7 ms with eight and 50.8 ms with sixteen. Communication was not the bottleneck: the script also records the total evaluation time of the busiest worker in each generation, and it came within 1% of $T_p$ in every row up to twelve workers and within 7% with sixteen, so almost all of each generation was spent evaluating. Sixteen workers on 8 physical cores share each core between two hardware threads, and another program was competing for the same cores; even eight workers could not each have a core to themselves. On this machine, eight workers bought a speedup of 4.6, and doubling to sixteen added less than one more.

Cheaper evaluations fared worse, as the model predicts, though for a different reason than it gives. With $T_f = 2.0$ ms the speedup was 3.42 with four workers and 4.53 with sixteen (the model predicted 3.87 and 13.06). With $T_f = 0.19$ ms it peaked at 3.17 with sixteen workers, against a predicted 5.05; here the 1.14 ms fixed cost per generation, which Amdahl's law treats as serial work, is already 9% of the sequential generation time. In every configuration the final population's best fitness was identical to the sequential run's, as it must be: the parallel implementation did not change the algorithm.

The general lesson is that $T_f$ and $T_c$ should be measured on the hardware that will run the algorithm, under the load it will actually carry, and with as many workers as will be used. The earlier [[document-similarity|document similarity]] experiment in the information retrieval part of this site met the same limit from the other side: when each task is cheap, the fixed cost of starting and feeding worker processes outweighs the work they share.

## Uneven evaluation times

The third part of the script gives each evaluation a cost of $5\,\text{ms} \times m$, with $m$ drawn uniformly from $[0.1, 1.9]$, and runs 640 evaluations on 8 workers with a population of 16, in two ways. The synchronous version submits each generation's 16 evaluations together, letting an idle worker take the next waiting task, and waits for all of them. The asynchronous version keeps 8 evaluations in flight and, as each finishes, inserts the result by replacing the worst member if it is better and submits one new child. Over five alternating repetitions (medians):

| Scheme | Wall time | Utilization of the 8 workers |
|---|---|---|
| Synchronous | 0.854 s | 0.47 |
| Asynchronous | 0.627 s | 0.63 |

The total evaluation work was about 3.2 seconds in both cases, and the asynchronous scheme finished it in 73% of the synchronous time (median of the paired ratios). Neither approaches full utilization, because of the same per-message overhead and shared cores as before, but removing the barrier recovered a large part of the idle time. The comparison measures throughput only. The two schemes are different algorithms, a generational one and a steady-state one, so the populations they produce differ, and the right choice depends on whether the evaluations or the search dynamics matter more.

## Clusters and accelerators

The same design scales from cores to machines, with $T_c$ now a network round trip and $T_f$ often a full simulation. Its weak point at large scale is the master, which must send every genome and receive every fitness value. Salimans, Ho, Chen, Sidor, and Sutskever (2017) removed most of that traffic for an evolution strategy that trains neural network policies. Every worker knows the random seeds of all the others, so each can reconstruct every perturbation of the parameters itself, and the workers need to exchange only scalar returns. They report scaling to over a thousand parallel workers and solving 3D humanoid walking in 10 minutes.

On graphics processors and other accelerators the picture changes again. When the fitness function can be written as array operations, the whole population can be evaluated as one batch, and the master-slave distinction collapses into vectorization. Libraries such as evosax (Lange, 2023) implement evolution strategies and genetic algorithms in JAX, so that the search itself runs on the accelerator alongside a fitness function written in the same framework. This works only when the evaluation itself can be expressed in that form; a fitness function that calls an external simulator remains a task for a pool of conventional workers.

## When it pays

Master-slave evaluation is worth using when evaluation dominates the generation time and the evaluations are independent. It requires no change to the algorithm's design, and in its synchronous form it keeps every property of the sequential algorithm, including reproducibility. Its benefit is bounded by the serial work the master does, by the cost of communicating with each slave, and, as the measurement above showed, by how the slaves share the hardware. The asynchronous form trades reproducibility and the generational model for higher utilization when evaluation times vary. When more processors are available than one population can use, or when the goal is a different search rather than a faster one, the population itself can be divided, which is the subject of [[island-model-genetic-algorithms|island models]].

## References

- Alba, E., and Tomassini, M. (2002). Parallelism and evolutionary algorithms. *IEEE Transactions on Evolutionary Computation*, 6(5), 443–462.
- Amdahl, G. M. (1967). Validity of the single processor approach to achieving large scale computing capabilities. In *Proceedings of the AFIPS Spring Joint Computer Conference*, 30, 483–485.
- Cantú-Paz, E. (2000). *Efficient and Accurate Parallel Genetic Algorithms*, chapter 3. Kluwer Academic Publishers.
- Lange, R. T. (2023). evosax: JAX-based evolution strategies. In *Proceedings of the Companion Conference on Genetic and Evolutionary Computation (GECCO '23 Companion)*, 659–662.
- Salimans, T., Ho, J., Chen, X., Sidor, S., and Sutskever, I. (2017). Evolution strategies as a scalable alternative to reinforcement learning. arXiv:1703.03864.
- Scott, E. O., and De Jong, K. A. (2015). Understanding simple asynchronous evolutionary algorithms. In *Proceedings of the 2015 ACM Conference on Foundations of Genetic Algorithms XIII*, 85–98.
