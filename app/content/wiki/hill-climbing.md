---
title: Hill Climbing
summary: Local search on a neighborhood, specified completely in its four standard forms (first-improvement, steepest-ascent, stochastic, and first-choice), with the cost of a step weighed against the number of steps on a 100-city tour, the ways hill climbing gets stuck, and the (1+1) EA read as a hill climber with a global mutation operator.
tags: evolutionary computation, local search, optimization, algorithms
topic: local-search
---

Take a tour of the 100 cities in kroA100, a standard instance from the TSPLIB library (Reinelt, 1991), and put the cities in random order. The resulting tour is typically about eight times as long as the shortest one, whose length, 21,282, is known. Now look at every pair of edges in the tour and ask how much shorter the tour would be if those two edges were removed and the tour reconnected by reversing the path between them. Make the change that shortens the tour the most, and repeat until no pair of edges gives any improvement. Starting from 30 random tours, this procedure needed a median of 104 such moves and ended at tours a median of 6.8% longer than the optimum. It never reached the optimum, and when it stopped, it could not tell how far away the optimum was.

That procedure is **hill climbing**, the simplest form of local search. It holds one candidate solution, looks only at solutions that differ from it by one small change, and moves to a better one until there is none. This article specifies the standard variants completely, measures what each one costs, describes how they fail, and connects hill climbing to the simplest evolutionary algorithm. The remedies for its failures are the subject of [[escaping-local-optima|escaping local optima]].

## The three ingredients

A local search problem has three parts (Russell and Norvig, 2020, §4.1):

- a set $X$ of **states**, each a complete candidate solution: a tour that visits every city, a bitstring, a placement of eight queens on a board;
- a **neighborhood** $N(x) \subseteq X$ for each state, the states reachable by one move;
- an **objective** $f : X \to \mathbb{R}$ to be maximized, or a cost to be minimized.

These are exactly the three parts of a [[fitness-landscapes|fitness landscape]], and the neighborhood is not given by the problem. It is a design choice. For the travelling salesman problem (TSP), the move in the example above is the **2-opt** move, introduced by Croes (1958) and generalized to $k$ edges by Lin (1965). It removes two edges and reconnects the two paths that remain in the only other way that gives a tour, which reverses one of them. A tour of $n$ cities has $n(n-3)/2$ distinct 2-opt moves, 4,850 for $n = 100$. For bitstrings of length $n$ the usual neighborhood is the $n$ strings one bit flip away. For the 8-queens problem with one queen per column, a move shifts one queen within its column, giving $8 \times 7 = 56$ neighbors.

Because the state is a complete solution, a local search needs almost no memory: one state, and the best value seen. It also produces an answer at any time, which is why local search is used on problems far too large to search systematically (Russell and Norvig, 2020, §4.1). The names follow the direction of improvement. When $f$ is a fitness to maximize, the search climbs; when it is a cost such as tour length, the same algorithm is called descent. This article writes $f$ as a quantity to maximize, and the TSP examples minimize tour length.

## Four variants, completely specified

Every hill climber repeats one step: from the current state $x$, choose a neighbor $y$ by some rule, and move to it if $f(y) > f(x)$. They differ in how $y$ is chosen and therefore in how many neighbors must be evaluated per step. Eiben and Smith (2015, §10.2) call this choice the **pivot rule**: stop at the first improving neighbor (**greedy ascent**, also called first improvement) or examine them all and take the best (**steepest ascent**). Russell and Norvig (2020, §4.1.1) add two randomized variants. A complete specification must also say how ties are broken and when the search stops, since an algorithm that leaves these open is not deterministic given a random seed, and its results cannot be reproduced.

**First-improvement hill climbing** (sometimes called simple hill climbing).

1. Fix an order on the moves, for example the 2-opt moves $(i, j)$ sorted by $i$, then by $j$.
2. Scan the neighbors of $x$ in that order. Move to the first neighbor $y$ with $f(y) > f(x)$.
3. After a move, start the next scan from the beginning of the order. (A common alternative continues from where the last scan stopped. The two can end at different local optima.)
4. Stop when a complete scan finds no improving neighbor.

**Steepest-ascent hill climbing.**

1. Evaluate every neighbor of $x$.
2. Let $f^* = \max_{y \in N(x)} f(y)$. If $f^* \le f(x)$, stop.
3. Otherwise move to a neighbor with value $f^*$. If several share it, choose by a fixed rule, such as the first in the move order, or uniformly at random.

**Stochastic hill climbing** (Russell and Norvig, 2020, §4.1.1).

1. Evaluate every neighbor of $x$ and collect the improving ones, $U = \{ y \in N(x) : f(y) > f(x) \}$.
2. If $U$ is empty, stop.
3. Otherwise move to a member of $U$ chosen at random: uniformly, or with probability that increases with the size of the improvement.

**First-choice hill climbing** (Russell and Norvig, 2020, §4.1.1).

1. Generate neighbors of $x$ at random, one at a time, and move to the first one that is better than $x$.
2. The stopping rule has to be chosen. If neighbors are drawn without replacement, in a fresh random order at each step, the search knows it is at a local optimum when the order is exhausted. If they are drawn with replacement, it must stop after some fixed number of consecutive failures, and it may then stop at a state that still has an improving neighbor.

Russell and Norvig recommend first-choice hill climbing when a state has very many neighbors, since it usually evaluates only a few of them per step. Stochastic hill climbing, in their account, usually climbs more slowly than steepest ascent but sometimes finds better solutions.

All four stop at a **local optimum**, a state no neighbor improves on (first-choice only when it draws without replacement), and all four certify it the same way: by evaluating the whole neighborhood once and finding nothing better. That final scan is unavoidable for any variant that stops only at a true local optimum.

## Cost per step against number of steps

The cost of a hill climb is the number of steps times the cost of a step, and the variants trade one against the other. Steepest ascent takes the largest improvement available, so it needs few steps, but every step costs a full scan of the neighborhood. First-improvement and first-choice take smaller improvements, so they need more steps, but a step ends as soon as an improvement turns up, which early in a climb is almost immediately.

The four variants were run on kroA100 with the 2-opt neighborhood. Each of 30 seeded runs started all four from the same random tour, and an evaluation is the computation of one move's change in tour length. First-choice drew moves without replacement, steepest ascent broke ties by move order, and stochastic hill climbing chose uniformly among improving moves. Medians, with interquartile ranges in parentheses:

| Variant | Steps | Evaluations | Evaluations per step | Final tour above optimum |
|---|---|---|---|---|
| First-improvement | 390 (376 to 407) | 591,039 (505,596 to 692,742) | 1,589 (1,227 to 1,771) | 5.63% (3.43 to 7.59) |
| Steepest ascent | 104 (102 to 108) | 506,825 (499,550 to 527,438) | 4,897 (4,895 to 4,898) | 6.80% (4.56 to 8.79) |
| First-choice | 330 (312 to 342) | 29,974 (27,841 to 32,519) | 92 (84 to 104) | 10.93% (6.09 to 13.47) |
| Stochastic | 329 (314 to 342) | 1,600,500 (1,525,325 to 1,664,762) | 4,865 (4,864 to 4,865) | 8.50% (5.84 to 12.67) |

Several things are visible. Steepest ascent took a quarter as many steps as first-improvement but used about as many evaluations, because each of its steps cost the full 4,850 (the ratio is slightly above 4,850 because the per-run ratio counts the final scan, which made no move). First-improvement's cost per step is high for a different reason: it restarts its scan from the first move after every step, and near the end of a climb the improving moves are few and late in the order. First-choice, which looks at moves in random order, found an improvement after about 92 evaluations per step, and the whole climb cost about one seventeenth of steepest ascent's. Stochastic hill climbing combined the worst of both: as many steps as first-choice, at the full cost of steepest ascent.

Cheaper climbs did not give equally good tours. The first-choice tours were the longest, a median of 10.9% above the optimum against 5.6% for first-improvement. The interquartile ranges overlap, and this is one instance, so the ordering of tour quality is suggestive rather than settled. What is settled is the cost: per unit of computation, first-choice is far cheaper, which makes it attractive as the inner loop of a method that climbs many times, such as random restarts. The comparison changes with the neighborhood. A larger neighborhood, such as 3-opt, has fewer local optima but costs more per scan, and fast TSP implementations cut the scan cost with candidate lists of each city's nearest neighbors (Lourenço, Martin, and Stützle, 2003). The script is `tools/experiments/evolution/hill_climbing.py` in the site repository.

## Where hill climbing gets stuck

A hill climber that accepts only strict improvements stops at the first local optimum it reaches. The structure of the fitness landscape decides how often that is a poor place to stop. Russell and Norvig (2020, §4.1.1) name three features.

**Local maxima.** A local maximum is higher than all its neighbors but lower than the global maximum. Every run in the table above ended at a 2-opt local optimum that was not the global one. On the 8-queens problem, Russell and Norvig's running example, the objective is the number of pairs of queens that attack each other, to be minimized. Steepest descent from a random placement reaches a solution only about 14% of the time and stops at a local minimum otherwise, after a climb of only three or four moves ([[hill-climbing-8-queens-8-puzzle|hill climbing on 8-queens and the 8-puzzle]] reproduces this over 30,000 runs).

**Plateaus.** A plateau is a region of neighboring states with equal value. Two kinds are worth distinguishing. A **flat local maximum** has no higher neighbor anywhere on its edge, so no amount of wandering helps. A **shoulder** is a plateau with an uphill edge somewhere, so progress is possible if the search keeps moving. A strict hill climber stops on both. Allowing **sideways moves** to neighbors of equal value lets it cross a shoulder, but on a flat maximum it would wander forever, so the number of consecutive sideways moves must be capped. The 8-queens problem has many shoulders, and allowing up to 100 consecutive sideways moves raises the success rate of steepest descent from about 14% to about 94%, at the price of longer climbs ([[escaping-local-optima|escaping local optima]] gives the numbers).

**Ridges.** A ridge is a sequence of local maxima that rises, but in a direction no single move follows. A small example makes the geometry concrete. On the integer grid $0 \le x, y \le 10$, let

$$f(x, y) = (x + y) - 10\,(x - y)^2,$$

with moves that change one coordinate by $\pm 1$. Along the diagonal, $f(k, k) = 2k$, rising from 0 to 20. But from any diagonal point, every move leaves the diagonal: $f(k + 1, k) = 2k + 1 - 10 = 2k - 9$, which is lower. Every diagonal point is therefore a local maximum, and a hill climber started at $(0, 0)$ stops at once with $f = 0$, although $f(10, 10) = 20$. A move along the diagonal, changing both coordinates at once, would climb the ridge directly. The ridge is a property of the objective together with the move set, as all of these features are.

In two dimensions the remedy looks obvious: add the diagonal move. In a problem with thousands of variables, the useful combined moves are not known in advance, and adding all combinations makes the neighborhood too large to scan. This is the general tension in choosing a neighborhood: a small one is cheap to scan and has many local optima, a large one has fewer local optima and is expensive.

## The (1+1) EA: a hill climber with a global mutation operator

The simplest evolutionary algorithm differs from a stochastic hill climber in one respect. The **$(1+1)$ EA** on bitstrings of length $n$ keeps one parent $x$, creates one child $y$ by flipping each bit independently with probability $1/n$, and replaces $x$ by $y$ if $f(y) \ge f(x)$ (Droste, Jansen, and Wegener, 2002). It is the bitstring counterpart of the $(1+1)$ evolution strategy from the [[history-of-evolutionary-computation|early history of evolutionary computation]]. Compare it with **randomized local search**, which flips exactly one bit chosen uniformly at random and makes the same acceptance test. Apart from accepting moves to equal values, which lets it drift across plateaus, randomized local search is first-choice hill climbing with sampling with replacement and no stopping rule.

The difference lies in the neighborhood. Randomized local search can reach only the $n$ strings at Hamming distance 1. The mutation operator of the $(1+1)$ EA can produce any string at all: a particular string at Hamming distance $k$ arises with probability

$$\left(\frac{1}{n}\right)^{k} \left(1 - \frac{1}{n}\right)^{n-k},$$

which is never zero. The operator is called **global** for this reason. Under it, every state is a neighbor of every other, so in the strict sense of the definition the $(1+1)$ EA has no local optima except the global ones. What it has instead is waiting times. If the only improvement on a state lies $k$ bits away, the probability of producing it in one step is at most $n^{-k}$, so the expected wait is at least $n^k$ steps. Droste, Jansen, and Wegener (2002) made this exact with the functions $\mathrm{Jump}_m$, which rise with the number of ones except for a gap of width $m$ just below the all-ones optimum. They proved that the expected optimization time of the $(1+1)$ EA on $\mathrm{Jump}_m$ is $\Theta(n^m + n \log n)$. For $m = 1$ that is the $\Theta(n \log n)$ of OneMax, and for the trap function, where the gap spans the whole space, it is $\Theta(n^n)$. Randomized local search, by contrast, once it reaches the edge of a gap of width 2 or more, never crosses it.

So the $(1+1)$ EA is best read as a stochastic hill climber on a weighted neighborhood: it mostly makes one- or two-bit moves, and occasionally a long jump. [[fitness-landscapes|Fitness landscapes]] shows the consequence on NK problems, where most of the runs that found the global optimum had passed through a local optimum of the one-bit-flip neighborhood on the way. The $(1+1)$ EA also shows why the fitness landscape depends on the algorithm: the same function can have thousands of local optima for randomized local search and none, strictly speaking, for the $(1+1)$ EA.

## Hill climbing elsewhere

Hill climbing appears inside many algorithms that are not usually called by that name. [[k-means|K-means]] is one. Lloyd's algorithm alternates two steps, neither of which can raise the residual sum of squares, and it stops when neither step changes anything. That point is a local minimum of the objective with respect to those two steps, not necessarily the global minimum, and the standard remedy, running K-means from several starting points and keeping the best result, is random-restart hill climbing ([[k-means-in-practice|K-means in practice]] measures how much the start matters on Reuters). Some evolutionary algorithms also apply a hill climber to each offspring before it competes. Eiben and Smith (2015, ch. 10) treat these hybrids as **memetic algorithms**, in which local search refines what the evolutionary search finds.

The common lesson is the one this topic is built around. Hill climbing is fast, and on smooth problems it is enough. Its weakness is that it cannot accept a worse state, so it ends wherever the first local optimum lies. [[escaping-local-optima|Escaping local optima]] covers the main remedies: sideways moves, restarts, simulated annealing, tabu search, iterated local search, and finally the population of an evolutionary algorithm. [[hill-climbing-8-queens-8-puzzle|Hill climbing on 8-queens and the 8-puzzle]] applies steepest descent to two classic puzzles.

## References

- Croes, G. A. (1958). A method for solving traveling-salesman problems. *Operations Research*, 6(6), 791–812.
- Droste, S., Jansen, T., and Wegener, I. (2002). On the analysis of the (1+1) evolutionary algorithm. *Theoretical Computer Science*, 276(1–2), 51–81.
- Eiben, A. E., and Smith, J. E. (2015). *Introduction to Evolutionary Computing*, 2nd ed., chapter 10. Springer.
- Lin, S. (1965). Computer solutions of the traveling salesman problem. *Bell System Technical Journal*, 44(10), 2245–2269.
- Lourenço, H. R., Martin, O. C., and Stützle, T. (2003). Iterated local search. In F. Glover and G. A. Kochenberger (Eds.), *Handbook of Metaheuristics*, 320–353. Kluwer Academic Publishers.
- Reinelt, G. (1991). TSPLIB: A traveling salesman problem library. *ORSA Journal on Computing*, 3(4), 376–384.
- Russell, S., and Norvig, P. (2020). *Artificial Intelligence: A Modern Approach*, 4th ed., section 4.1. Pearson.
