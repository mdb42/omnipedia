---
title: Escaping Local Optima
summary: How local search gets past the first local optimum it reaches. Sideways moves, random restarts and their expected cost, simulated annealing and the logarithmic cooling result of Geman and Geman and of Hajek, tabu search, iterated local search, and populations, compared at equal evaluation budgets on a 100-city TSPLIB instance.
tags: evolutionary computation, local search, optimization, simulated annealing, tabu search
topic: local-search
---

A [[hill-climbing|hill climber]] with the 2-opt neighborhood, started from a random tour of the 100 cities in the TSPLIB instance kroA100, stops after about a hundred moves at a tour roughly 7% longer than the optimum. Nothing in the neighborhood of that tour is shorter. Every way out goes uphill first, through longer tours, and a hill climber never takes such a step. The methods in this article are different answers to one question: how should a search decide when to accept a worse state, or when to abandon the current state altogether?

There are four broad answers. Start again somewhere else (random restarts). Accept worse moves at random, less and less often over time (simulated annealing). Accept the best available move even when it is worse, and use memory to avoid walking straight back (tabu search). Kick the current local optimum just hard enough to leave its basin, and climb again (iterated local search). A fifth answer, keeping many states at once, leads to evolutionary algorithms. The four single-state methods are compared at the end on kroA100, with every method given the same number of evaluations.

## Sideways moves

The cheapest change helps only on plateaus. A hill climber that accepts only strict improvements stops on a **shoulder**, a flat region with an uphill exit somewhere along its edge. Accepting **sideways moves** to neighbors of equal value lets it keep walking until it finds the exit. On a flat local maximum, which has no exit, it would walk forever, so the number of consecutive sideways moves must be capped (Russell and Norvig, 2020, §4.1.1).

The 8-queens problem, minimizing the number of pairs of queens that attack each other, shows the size of the effect. In the experiment of [[hill-climbing-8-queens-8-puzzle|hill climbing on 8-queens and the 8-puzzle]], 30,000 runs of steepest descent from random placements reached a solution 14.02% of the time. With up to 100 consecutive sideways moves allowed, they reached one 94.28% of the time. The cost was longer climbs, a mean of 19.16 moves for a success and 60.68 for a failure, against 4.09 and 3.05 without sideways moves. The same experiment shows that sideways moves need randomness: when ties between equally good neighbors are broken by a fixed rule, the walk across a plateau falls into a loop, and the success rate with sideways moves is only 32.45%. Sideways moves do nothing for a strict local optimum, where every neighbor is worse, and on most problems with real-valued objectives exact ties are rare. The remaining methods deal with strict local optima.

## Random restarts

**Random-restart hill climbing** runs a hill climber to a local optimum, starts again from a new random state, and keeps the best state found across all climbs. If each climb independently reaches a global optimum with probability $p$, the number of climbs until the first success follows a geometric distribution, and its expected value is

$$\mathbb{E}[\text{climbs}] = \frac{1}{p}.$$

Of these climbs, on average $(1 - p)/p$ fail before the one that succeeds. If a failed climb costs $c_f$ evaluations on average and a successful one $c_s$, the expected cost of finding the optimum is

$$\mathbb{E}[\text{cost}] = c_s + \frac{1 - p}{p}\, c_f.$$

For the 8-queens problem above, $p = 0.1402$, so about 7.1 climbs are needed on average, and the expected number of moves is $4.09 + (0.8598 / 0.1402) \times 3.05 \approx 22.8$. With sideways moves, $p = 0.9428$, and the expected number of moves is $19.16 + (0.0572 / 0.9428) \times 60.68 \approx 22.8$ as well. The two strategies cost about the same; sideways moves buy fewer restarts with longer climbs.

The success probability $p$ is the fraction of the search space inside the basin of attraction of the global optimum, weighted by how starting states are drawn. On small problems it can be computed exactly. The table below uses the NK fitness landscapes of [[fitness-landscapes|fitness landscapes]], with $N = 16$ loci each interacting with $K$ others, the same random instances. Steepest-ascent hill climbing with one-bit flips was run from every one of the $2^{16} = 65{,}536$ starting strings. A climb of $s$ moves costs $1 + 16(s + 1)$ evaluations: the start, one scan per move, and a final scan that finds no improvement. The script is `tools/experiments/evolution/hill_climbing.py` in the site repository.

| $K$ | Local optima | $p$ | Expected climbs $1/p$ | Mean moves per climb | Expected evaluations to reach the optimum |
|---|---|---|---|---|---|
| 0 | 1 | 1.0000 | 1.0 | 8.0 | 145 |
| 2 | 64 | 0.1266 | 7.9 | 5.0 | 772 |
| 4 | 173 | 0.0352 | 28.4 | 4.1 | 2,337 |
| 8 | 931 | 0.0079 | 127.0 | 2.6 | 7,512 |
| 15 | 3,813 | 0.0007 | 1,337.5 | 1.6 | 56,182 |

As epistasis grows, the basin of the global optimum shrinks, the climbs get shorter, and the number of restarts needed grows quickly. On these small instances restarts are still effective. With $K = 4$, random restarts need about 2,300 evaluations on average, while the $(1+1)$ EA in [[fitness-landscapes|fitness landscapes]] found the optimum of the same instance in only 10 of 30 runs within 20,000 evaluations.

Restarts become less useful as problems grow. Each climb is an independent sample from the distribution of local optima, so restarts can only find what that distribution puts some weight on. Lourenço, Martin, and Stützle (2003) point out that on large instances, empirical studies and general arguments indicate that the costs of local optima found from random starts have a mean a fixed percentage above the optimum and a distribution that becomes more and more sharply peaked around that mean as the instance grows. Independent sampling then almost never reaches the lower tail, where the good solutions are. The remaining methods search near good solutions already found instead of sampling afresh.

## Simulated annealing

Simulated annealing accepts worse moves at random, with a probability that depends on how much worse they are and on a parameter, the temperature, that falls during the run. It comes from statistical physics. To estimate the properties of a system of interacting particles, Metropolis, Rosenbluth, Rosenbluth, Teller, and Teller (1953) moved one particle at a time and accepted a move that changed the energy by $\Delta$ always if $\Delta \le 0$, and otherwise with probability $e^{-\Delta / kT}$. Run long enough at a fixed temperature, this process samples states with the Boltzmann distribution, in which a state of energy $E$ has probability proportional to $e^{-E/kT}$. At low temperature that distribution is concentrated on the lowest-energy states. Kirkpatrick, Gelatt, and Vecchi (1983) proposed treating the cost of an optimization problem as the energy, and lowering the temperature slowly, as a metal is annealed by slow cooling to reach a low-energy crystal structure. They applied the method to the partitioning and placement of circuits on computer chips and to the travelling salesman problem. Černý (1985) developed the same idea independently for the travelling salesman problem.

For minimizing a cost $f$, with the constant $k$ absorbed into $T$:

1. Start from a state $x$ and a temperature $T_0$.
2. At step $k$, draw a neighbor $y$ of $x$ uniformly at random and compute $\Delta = f(y) - f(x)$.
3. If $\Delta \le 0$, move to $y$. Otherwise move to $y$ with probability $e^{-\Delta / T_k}$.
4. Lower the temperature according to the **cooling schedule**, and repeat until the budget runs out. Keep the best state seen.

At high temperature nearly every move is accepted, and the search is close to a random walk. At low temperature almost no worsening move is accepted, and the search is a first-choice hill climber. The schedule controls the passage between the two. For a move that lengthens a tour by 50, the acceptance probability is $e^{-0.5} = 0.61$ at $T = 100$, $e^{-5} = 0.0067$ at $T = 10$, and $e^{-50} \approx 2 \times 10^{-22}$ at $T = 1$.

### Cooling schedules

The most common schedule in practice is **geometric**: $T_{k+1} = \alpha T_k$ for a constant $\alpha$ slightly below 1. The experiment below cools geometrically from $T_0 = 100$ to $T = 1$ over the whole run, which for 2 million steps means $\alpha = 0.01^{1/2{,}000{,}000} \approx 0.9999977$.

Whether annealing finds a global optimum with certainty, given enough time, was settled for finite problems in the 1980s. Geman and Geman (1984), working on image restoration with a related sampler, proved convergence to the global minima for schedules of the form

$$T_k = \frac{c}{\log(k + 1)}$$

when the constant $c$ is large enough (log is the natural logarithm). Hajek (1988) found the exact condition. Assume that the state space is finite, that any state can be reached from any other by a sequence of moves, and that the neighborhood satisfies **weak reversibility**: if state $j$ can be reached from state $i$ without passing through any state of cost above $E$, then $i$ can be reached from $j$ in the same way. (A symmetric neighborhood, such as 2-opt, satisfies this.) The **depth** of a local minimum $s$ that is not global is the smallest $d > 0$ such that some state of lower cost than $s$ can be reached from $s$ without exceeding cost $f(s) + d$: the height of the lowest pass out of its valley. Let $d^*$ be the largest depth of any local minimum that is not global, and suppose $T_k$ is nonincreasing and tends to 0. Hajek's theorem states that the probability that the state at step $k$ is a global minimum tends to 1 if and only if

$$\sum_{k=1}^{\infty} e^{-d^* / T_k} = \infty.$$

For the logarithmic schedule, $e^{-d^* \log(k+1)/c} = (k+1)^{-d^*/c}$, and this series diverges exactly when $d^*/c \le 1$. Annealing with $T_k = c/\log(k+1)$ therefore converges if and only if $c \ge d^*$.

The theorem guarantees convergence, not speed, and the logarithmic schedule is extremely slow. With $T_k = c / \log(k + 1)$, the temperature falls to a tenth of $c$ only after about 22,000 steps, to a twentieth after about $4.9 \times 10^8$, and lowering it from 100 at the first step to 1 would take about $2^{100} \approx 1.3 \times 10^{30}$ steps. Practical schedules cool much faster and give up the guarantee. Simulated annealing as used is a heuristic whose schedule must be tuned, with convergence theory as a statement about the limit.

## Tabu search

Tabu search, introduced by Glover (1986) and developed systematically in Glover (1989, 1990), takes a deterministic route. At every step it moves to the best neighbor, even if that neighbor is worse than the current state. On its own this would cycle: from a local optimum, the best move goes slightly uphill, and the best move from there goes straight back down. Tabu search prevents this with **short-term memory**. Some attribute of each recent move, such as the edges a 2-opt move removed, is declared tabu for a fixed number of iterations, the **tabu tenure**, and moves that would restore a tabu attribute are forbidden. An **aspiration criterion** overrides the prohibition for a move good enough to be worth making anyway, most simply one that would produce the best state found so far.

The version used below for the TSP is:

1. Start from a random tour. At each iteration, evaluate every 2-opt move.
2. A move is **tabu** if either edge it would add was removed within the last 40 iterations. A tabu move is still admissible if it would produce a tour shorter than the best found so far.
3. Make the admissible move with the smallest change in length, whether that change is negative or positive (ties broken by move order), and mark the two removed edges tabu for 40 iterations. If no move is admissible, the iteration makes no move.
4. Keep the best tour found, and stop when the budget is spent.

Because it evaluates the whole neighborhood every iteration, tabu search pays the cost of steepest ascent at every step. The tenure governs the balance between staying near good solutions and moving away. Too short, and the search falls back into the local optimum it just left; too long, and good moves stay forbidden. Glover's full method adds longer-term memory for intensification and diversification, which the plain version here omits.

## Iterated local search

Iterated local search treats a hill climber as a black box and searches the space of its local optima (Lourenço, Martin, and Stützle, 2003). Its structure is:

1. Run the local search from an initial state to a local optimum $s^*$.
2. **Perturb** $s^*$ to get a new state $s'$.
3. Run the local search from $s'$ to a local optimum $s^{*\prime}$.
4. Apply an **acceptance criterion** to choose between $s^*$ and $s^{*\prime}$ as the new current state, and return to step 2.

The perturbation must be strong enough that the local search does not simply return to $s^*$, and weak enough that the result is not effectively a random restart. For the TSP, the standard perturbation is the **double-bridge** move: cut the tour into four segments $A\,B\,C\,D$ and reconnect them as $A\,C\,B\,D$. Lourenço, Martin, and Stützle (2003) note that nearly all iterated local search studies of the TSP use this kind of perturbation, which changes four edges, can join cities that are far apart, and is not easily undone by 2-opt, 3-opt, or Lin-Kernighan local search. It descends from the large-step Markov chains of Martin, Otto, and Felten (1991), which applied a special four-edge change followed by local search, with an annealing-like acceptance rule. The acceptance criterion ranges from **Better**, which accepts $s^{*\prime}$ only if it improves on $s^*$, to a random walk that always accepts it. The version used below accepts $s^{*\prime}$ if it is no longer than $s^*$, uses steepest-descent 2-opt as the local search, and chooses the three cut points uniformly at random.

## Experiment: four methods at equal budgets

The four methods were compared on kroA100 (100 cities, optimal tour length 21,282), all with the 2-opt neighborhood. An evaluation is the computation of one move's change in tour length, and every run of every method had the same budget of evaluations, starting from a random tour.

- **Hill climbing with restarts**: steepest-descent 2-opt to a local optimum, then a new random tour, until the budget is spent.
- **Simulated annealing**: one random 2-opt move per evaluation, geometric cooling from $T_0 = 100$ to $T = 1$ over the budget.
- **Tabu search**: as specified above, with tenure 40 (an edge removed at one iteration stays tabu through the next 39).
- **Iterated local search**: as specified above.

The annealing temperatures and the tabu tenure were chosen in a small pilot on seeds outside the reported runs, at the smaller budget, and were not retuned for the larger one. Each method had 30 seeded runs. The table gives the median excess of the best tour over the optimum, with the interquartile range, and the number of runs that found an optimal tour.

| Method | 2 million evaluations | Optimal | 10 million evaluations | Optimal |
|---|---|---|---|---|
| Hill climbing with restarts | 4.64% (3.33 to 5.12) | 0 / 30 | 1.93% (1.33 to 2.61) | 0 / 30 |
| Simulated annealing | 0.49% (0.30 to 0.84) | 4 / 30 | 0.44% (0.26 to 0.62) | 3 / 30 |
| Tabu search | 3.20% (2.21 to 4.29) | 0 / 30 | 1.79% (0.93 to 2.73) | 0 / 30 |
| Iterated local search | 2.27% (1.35 to 3.02) | 0 / 30 | 0.40% (0.01 to 1.10) | 8 / 30 |

At 2 million evaluations, simulated annealing is far ahead, and the reason is the cost of a step. Annealing spends one evaluation per move. The other three scan all 4,850 moves before each move, so 2 million evaluations allow them only 412 full scans. A steepest descent from a random tour needs about 100 of those, which left hill climbing with restarts a median of 3 complete climbs, and tabu search 412 iterations in total, a quarter of them spent on the first descent. Iterated local search did better than both because after a double-bridge kick only a few edges are wrong, and the descent back to a local optimum takes a few scans instead of a hundred; it completed a median of 59 kicks.

At 10 million evaluations, the order changes. Hill climbing with restarts improves, with 19 climbs per run, but remains the weakest. Tabu search, with 2,061 iterations, improves to about the same level. Iterated local search, with a median of 384 kicks, now matches simulated annealing in median and found the optimum in 8 runs, although its spread is wider. Simulated annealing barely improves with the longer schedule. Its temperatures were tuned at the smaller budget, and a schedule that cools five times more slowly is not automatically better.

These numbers describe plain textbook implementations on one instance, and they should not be read as a general ranking. Fast implementations restrict each scan to candidate lists of each city's nearest neighbors and, in iterated local search, skip cities whose surroundings have not changed since the last scan (Lourenço, Martin, and Stützle, 2003). That greatly reduces the cost of a step, increasingly so on larger instances, and would change this comparison. The general point survives that caveat. Comparisons at an equal budget depend on what a step costs, and every method here has parameters, such as a schedule, a tenure, or a perturbation strength, that decide its behavior as much as its idea does. The [[no-free-lunch-theorems|No Free Lunch theorems]] add that no ranking can hold over all problems. The script is `tools/experiments/evolution/local_search.py` in the site repository.

## A population as another answer

Every method above follows a single trajectory, and escapes by changing how that trajectory moves. A different answer is to keep many states at once. Russell and Norvig (2020, §4.1.3) describe **local beam search**, which keeps $k$ states, generates all their neighbors, and keeps the best $k$ of the combined set. It is not the same as $k$ independent restarts: states with good neighbors attract the search, and the beam can collapse onto one region. Their **stochastic beam search** chooses the $k$ survivors at random with probability increasing in fitness, which, as Russell and Norvig observe (2020, §4.1.3–4.1.4), resembles natural selection and leads directly to evolutionary algorithms.

An evolutionary algorithm adds two things to a stochastic beam. Recombination builds new states from parts of several existing ones, so a population can combine features that separate trajectories found independently. Selection pressure, how strongly the fitter states are preferred, then plays a part similar to temperature in annealing: strong pressure behaves like hill climbing and loses diversity quickly ([[selection-pressure-and-premature-convergence|selection pressure and premature convergence]]), and weak pressure behaves like a random walk. The [[simple-genetic-algorithm|simple genetic algorithm]] is the standard example. Population methods and local search are also combined: Eiben and Smith (2015, ch. 10) describe memetic algorithms, which apply local search to the members of an evolving population, so that the population explores and the local search refines.

## References

- Černý, V. (1985). Thermodynamical approach to the traveling salesman problem: An efficient simulation algorithm. *Journal of Optimization Theory and Applications*, 45(1), 41–51.
- Eiben, A. E., and Smith, J. E. (2015). *Introduction to Evolutionary Computing*, 2nd ed., chapter 10. Springer.
- Geman, S., and Geman, D. (1984). Stochastic relaxation, Gibbs distributions, and the Bayesian restoration of images. *IEEE Transactions on Pattern Analysis and Machine Intelligence*, PAMI-6(6), 721–741.
- Glover, F. (1986). Future paths for integer programming and links to artificial intelligence. *Computers & Operations Research*, 13(5), 533–549.
- Glover, F. (1989). Tabu search, part I. *ORSA Journal on Computing*, 1(3), 190–206.
- Glover, F. (1990). Tabu search, part II. *ORSA Journal on Computing*, 2(1), 4–32.
- Hajek, B. (1988). Cooling schedules for optimal annealing. *Mathematics of Operations Research*, 13(2), 311–329.
- Kirkpatrick, S., Gelatt, C. D., Jr., and Vecchi, M. P. (1983). Optimization by simulated annealing. *Science*, 220(4598), 671–680.
- Lourenço, H. R., Martin, O. C., and Stützle, T. (2003). Iterated local search. In F. Glover and G. A. Kochenberger (Eds.), *Handbook of Metaheuristics*, 320–353. Kluwer Academic Publishers.
- Martin, O., Otto, S. W., and Felten, E. W. (1991). Large-step Markov chains for the traveling salesman problem. *Complex Systems*, 5(3), 299–326.
- Metropolis, N., Rosenbluth, A. W., Rosenbluth, M. N., Teller, A. H., and Teller, E. (1953). Equation of state calculations by fast computing machines. *Journal of Chemical Physics*, 21(6), 1087–1092.
- Russell, S., and Norvig, P. (2020). *Artificial Intelligence: A Modern Approach*, 4th ed., section 4.1. Pearson.
