---
title: Hill Climbing on 8-Queens and the 8-Puzzle
summary: The first CSC 742 assignment rebuilt as a reproducible experiment. Steepest-descent hill climbing solves 14% of random 8-queens boards and 94% with sideways moves, matching Russell and Norvig, while on the 8-puzzle it almost always stalls, and an exhaustive count of all 181,440 puzzle states shows why.
tags: evolutionary computation, hill climbing, local search, 8-queens, 8-puzzle, course work
topic: local-search
---

Two puzzles that look alike behave very differently under hill climbing. On the 8-queens problem, a steepest-descent hill climber started from a random board solves about one instance in seven, and a few random restarts or a budget of sideways moves raise that to nearly every instance. On the 8-puzzle, the same algorithm with the textbook heuristic stops before reaching the goal on 999 of 1,000 random instances, and neither sideways moves nor a better heuristic changes the picture much. The difference says more about the problems than about the algorithm, and it is a compact lesson in when local search is the right tool.

The first assignment of CSC 742 asked for exactly this comparison: hill climbing on the 8-puzzle with the number of misplaced tiles as the heuristic, and on 8-queens with the number of attacking pairs, reporting runs that succeed and runs that get stuck, and explaining how random restarts help. The original report and code are not available, so this article rebuilds the assignment as a seeded experiment, compares it with the figures that Russell and Norvig (2020) publish for 8-queens, and adds an exhaustive analysis of the 8-puzzle. The general algorithm is described in [[hill-climbing|hill climbing]], and the remedies used here, sideways moves and restarts, in [[escaping-local-optima|escaping local optima]].

## The two problems

**8-queens.** Place eight queens on a chessboard so that no two attack each other along a row, a column, or a diagonal. Russell and Norvig (2020, §4.1.1) use a **complete-state formulation**: every state has all eight queens on the board, one in each column, so a state is a list of eight row numbers and there are $8^8 = 16{,}777{,}216$ states. The heuristic $h$ counts the pairs of queens that attack each other, directly or through another queen in between. If $k$ queens share a row or a diagonal, they contribute $\binom{k}{2}$ pairs, so

$$h = \sum_{\ell} \binom{k_\ell}{2},$$

where the sum runs over the 8 rows and the 30 diagonals of both directions, and $k_\ell$ is the number of queens on line $\ell$. A solution has $h = 0$. A move takes one queen to another square in its own column, so every state has $8 \times 7 = 56$ neighbors.

**The 8-puzzle.** Eight numbered tiles and a blank sit on a 3 by 3 grid. A move slides a tile adjacent to the blank into it. The goal used here has the blank in the top-left corner and the tiles 1 to 8 in reading order. Two standard heuristics estimate the distance to the goal (Russell and Norvig, 2020, §3.6): $h_1$, the number of misplaced tiles (the blank is not counted), and $h_2$, the sum over tiles of the Manhattan distance from each tile to its goal square. Both are **admissible**: they never overestimate the number of moves still needed, since every misplaced tile must move at least once, and every tile must travel at least its Manhattan distance, one square per move.

Not every arrangement of the tiles can reach the goal. Johnson and Story (1879) settled the question for the 15-puzzle: Johnson showed that half of the arrangements are unreachable, and Story showed that the other half can all be reached. The same parity argument works on the 3 by 3 board. Read the tiles in row order, ignoring the blank, and count **inversions**, pairs of tiles that appear in the wrong order. A horizontal move does not change the reading order. A vertical move carries one tile past the two tiles between its old and new positions, which changes the inversion count by $-2$, $0$, or $+2$. The parity of the inversion count never changes, so only the $9!/2 = 181{,}440$ arrangements with the goal's parity (an even count) are reachable. A breadth-first search from the goal in the experiment below visits exactly 181,440 states, which confirms that every one of them is reachable.

## The experiment

The script `tools/experiments/evolution/hill_climbing_puzzles.py` in the site repository implements everything below in standard-library Python. Its hill climber is **steepest descent**: at each step it scores every neighbor and moves to one with the lowest heuristic value. Without sideways moves, it stops as soon as the best neighbor is not strictly better than the current state. With sideways moves, it may also move to a best neighbor of equal value, up to 100 consecutive times; the counter resets after each strict improvement, as in Russell and Norvig's version. A **step** is one move. A run succeeds when the heuristic reaches 0.

When several neighbors tie for best, the book's pseudocode moves to one of them without saying which. The script implements two rules: **random** tie-breaking, which picks uniformly among the best neighbors with a seeded generator, and **first** tie-breaking, which takes the first best neighbor in a fixed order (column 0 to 7, then row 0 to 7). The difference turns out to matter a great deal.

## 8-queens results

Each configuration ran from 30,000 random boards, in 30 seeded batches of 1,000.

| Configuration | Solved | Mean steps when solved | Mean steps when stuck |
|---|---|---|---|
| No sideways moves, random ties | 14.02% | 4.09 | 3.05 |
| No sideways moves, first ties | 14.68% | 4.05 | 3.07 |
| Up to 100 sideways moves, random ties | 94.28% | 19.16 | 60.68 |
| Up to 100 sideways moves, first ties | 32.45% | 5.19 | 100.68 |
| Russell and Norvig, no sideways moves | about 14% | 4 | 3 |
| Russell and Norvig, 100 sideways moves | about 94% | 21 | 64 |

Across the 30 batches, the success rate without sideways moves had a median of 14.15% (interquartile range 13.0% to 14.7%), and with sideways moves and random ties a median of 94.25% (93.7% to 94.8%). The pooled 95% confidence intervals are 13.6% to 14.4% and 94.0% to 94.5%.

**Agreement with the book.** Russell and Norvig (2020, §4.1.1) report that steepest-ascent hill climbing gets stuck 86% of the time, taking about 4 steps when it succeeds and 3 when it gets stuck, and that allowing up to 100 consecutive sideways moves raises the success rate to about 94%, at a cost of about 21 steps per success and 64 per failure. The success rates and the step counts without sideways moves reproduce. With sideways moves, the reproduction takes 19.16 steps on success and 60.68 on failure, with standard errors of 0.11 and 1.20, so the gaps to 21 and 64 are larger than sampling error in this experiment. The book does not state how many boards it used or exactly what it counted as a step, and its pseudocode does not fix a tie-breaking rule, so the cause of the gap cannot be pinned down from the text. What the experiment does show is that the sideways-move figure depends heavily on the tie-breaking rule, which the pseudocode leaves open.

**Why tie-breaking matters.** Without sideways moves, the rule barely matters: 14.02% against 14.68%, in runs only three or four steps long. With sideways moves, the rule decides the outcome. Under first tie-breaking the chosen move is a function of the state alone, so once a stretch of sideways moves returns to a state it has visited, it repeats the same loop until the budget of 100 is spent. That happened in 65.63% of all runs, which accounts for almost every failure (67.55% of runs failed), and it explains why the failures average 100.68 steps. Random tie-breaking also revisits states, in 57.91% of runs, but it does not repeat the same loop, so the walk keeps exploring the plateau, and only 3.20% of runs ended with the sideways budget exhausted. A sideways move is useful only as part of a random walk across a plateau. Deterministic sideways moves on a plateau are a cycle.

### Random restarts

**Random-restart hill climbing** runs the hill climber from fresh random boards until one run succeeds. If each run succeeds independently with probability $p$, the number of runs needed is geometric with mean $1/p$. Russell and Norvig (2020, §4.1.1) add an expected step count: one successful run plus, on average, $(1 - p)/p$ failed ones,

$$E[\text{steps}] = s_{\text{ok}} + \frac{1 - p}{p}\, s_{\text{fail}},$$

where $s_{\text{ok}}$ and $s_{\text{fail}}$ are the mean step counts of successful and failed runs. With their figures this gives about 22 steps without sideways moves and about 25 with them. The script ran 10,000 restart trials for each setting, with random ties.

| Setting | Runs per solution, $1/p$ | Runs, measured | Steps, formula | Steps, measured |
|---|---|---|---|---|
| No sideways moves | 7.13 | 7.16 (median 5, IQR 2 to 10, max 53) | 22.81 | 22.89 (median 16) |
| Up to 100 sideways moves | 1.06 | 1.06 (median 1, max 5) | 22.85 | 23.00 (median 12) |

Restarts solved every trial. The geometric model fits closely, as it should, since the runs are independent. The measured restart figure with sideways moves, 23 steps rather than 25, follows from the lower per-run step counts above. The two strategies cost the same number of steps on average. Sideways moves spend their steps walking across plateaus; restarts spend them on short runs that end in local minima. Each step evaluates the same 56 neighbors either way.

For larger boards, the representation matters more than these tricks. Sosič and Gu (1991) placed one queen in each row and each column from the start, as a permutation, so that only diagonal conflicts remain, and swapped pairs of queens whenever a swap reduced the number of conflicts. With a careful initial placement, their algorithm solved the 3,000,000-queens problem in about 55 seconds on an IBM RS 6000/530 workstation. Choosing a formulation that rules out most conflicts before the search begins shapes the [[fitness-landscapes|fitness landscape]] the local search has to cross.

## 8-puzzle results

### Instances

The script generated six sets of 1,000 instances. Five are random walks of $d = 4$, 8, 16, 32, and 64 moves from the goal, never undoing the previous move. The sixth draws uniformly from all solvable states, by shuffling the tiles and keeping a permutation only if its inversion count is even. A random walk of $d$ moves is not an instance at distance $d$: short walks reach few distinct states, and long walks partly undo themselves, so the table gives the true optimal solution lengths, taken from the breadth-first search.

| Set | Distinct states | Mean optimal length | $h_1$, no sideways | $h_1$, 100 sideways | $h_2$ |
|---|---|---|---|---|---|
| depth 4 | 16 | 4.00 | 92.3% | 100.0% | 100.0% |
| depth 8 | 122 | 7.90 | 11.4% | 29.1% | 54.2% |
| depth 16 | 876 | 14.80 | 0.7% | 1.9% | 5.1% |
| depth 32 | 992 | 20.36 | 0.3% | 0.6% | 1.3% |
| depth 64 | 990 | 21.78 | 0.1% | 0.1% | 0.2% |
| uniform | 998 | 22.06 | 0.1% | 0.1% | 0.1% |

The table gives the percentage of instances that steepest-descent hill climbing solved, with random tie-breaking. One depth-32 walk happened to end at the goal itself, and it is counted as solved. Beyond the shallowest scrambles, hill climbing almost never solves the 8-puzzle with either heuristic.

### Why it fails: an exhaustive count

The state space is small enough to examine completely. The breadth-first search gives the exact distance of every state from the goal: the largest is 31 moves, and the mean is 21.97. The script then scores every move from every state, 483,840 moves in all.

| | $h_1$ (misplaced tiles) | $h_2$ (Manhattan distance) |
|---|---|---|
| Moves that leave $h$ unchanged | 77.08% | 0% |
| Moves that lower $h$ | 11.46% | 50.00% |
| Moves that raise $h$ | 11.46% | 50.00% |
| Non-goal states with no improving move | 125,999 (69.44%) | 44,291 (24.41%) |
| Non-goal states where $h$ equals the true distance | 78 (0.04%) | 2,350 (1.30%) |

**Plateaus dominate $h_1$.** A move changes the position of exactly one tile, so $h_1$ changes only if that tile leaves its goal square or enters it. Most moves do neither, and 77% of all moves leave $h_1$ unchanged. In 69% of non-goal states no move lowers $h_1$, so a hill climber without sideways moves stops on its first step. Sideways moves let it wander these plateaus, which helps a little (11.4% to 29.1% at depth 8), but the solutions it finds are longer than necessary: at depth 16 the solved runs took 16.5 more steps than the optimal solution, on average.

**$h_2$ has no plateaus, only local minima.** The moved tile goes one square closer to its goal square or one square farther away, so every move changes $h_2$ by exactly 1. The budget of sideways moves is never used, and the script's runs with and without it are identical. The fitness landscape of $h_2$ has no flat regions at all, yet a quarter of all states are local minima, where every move leads uphill.

**Strict descent can only succeed where the heuristic is exact.** Each move changes either heuristic by at most 1. A run without sideways moves lowers $h$ by exactly 1 at every step, so if it reaches the goal it does so in exactly $h(s)$ moves from its start $s$. That path is a solution, so the optimal length $h^*(s)$ is at most $h(s)$; admissibility gives $h(s) \le h^*(s)$; so $h(s) = h^*(s)$. Strict hill climbing can therefore succeed only from the states where the heuristic is exactly right: 78 states for $h_1$ and 2,350 for $h_2$, out of 181,439. The condition is necessary but not sufficient, since a random tie-break can still step into a state where the heuristic underestimates. It explains both the collapse of the success rate beyond the shallowest scrambles and why every success without sideways moves in the experiment was an optimal solution.

### A* with the same heuristics

The same heuristics that fail as hill-climbing objectives work well as guides for systematic search. A* expands states in order of $g + h$, the cost so far plus the heuristic, and with an admissible heuristic it returns an optimal solution (Russell and Norvig, 2020, §3.5.2). Both heuristics are also consistent, as the graph-search version in the script requires: a move costs 1 and changes either heuristic by at most 1. On the first 100 instances of every set, A* with either heuristic solved all of them, and every solution length matched the breadth-first distance.

| Set | Mean optimal length | Nodes expanded, $h_1$ (mean, median) | Nodes expanded, $h_2$ (mean, median) |
|---|---|---|---|
| depth 16 | 14.78 | 439.0, 518 | 100.2, 82.5 |
| depth 32 | 20.48 | 9,936.6, 4,221 | 1,121.1, 565.5 |
| uniform | 21.79 | 14,988.5, 7,947.5 | 1,524.9, 950 |

Here the better heuristic pays off directly: on uniform random instances, $h_2$ expands about a tenth as many nodes as $h_1$. A* never gets stuck, because it keeps every unexpanded state on its frontier and can always go back. Hill climbing keeps only the current state, so when its one candidate path runs into a local minimum, nothing remains to fall back on.

## What the two problems teach

**Local search suits problems where only the final state matters.** In 8-queens, any arrangement with no attacks is a solution, and the path to it is irrelevant. In the 8-puzzle, the start state is fixed and the sequence of moves is the answer. Russell and Norvig (2020, §4.1) draw the same distinction: local search is designed for problems in which the path to a goal does not matter. The 8-puzzle can be forced into the local-search mold, as the assignment did, but it is a path-finding problem.

**Restarts need a problem that can be restarted.** For 8-queens, a fresh random board is another valid starting point, and with $p = 0.14$ a solution arrives after about seven runs. For an 8-puzzle instance, a fresh random state is a different instance. Repeating runs from the same start state with random tie-breaking can still help, but without sideways moves only from the small set of states where descent can succeed at all.

**The heuristic shapes the search space.** For A*, $h_2$ beats $h_1$ simply by being larger, since both are admissible. For hill climbing, what matters is the shape of the surface: $h_1$ is mostly flat, and $h_2$ has no flat regions but many pits. The same function can be a good estimate of distance and a poor objective for local search. Each heuristic, together with the move set, defines its own fitness landscape, a point that [[fitness-landscapes|fitness landscapes]] makes about variation operators.

**Sideways moves are a random walk, and they need randomness.** On 8-queens, 100 sideways moves raise the success rate from 14% to 94% with random tie-breaking, and only to 32% with a fixed tie-breaking rule, because deterministic sideways moves cycle. On the 8-puzzle under $h_1$, they help a little and lengthen the solutions. Under $h_2$, which has no plateaus, they do nothing.

These are the problems that the rest of the course addresses with populations. A [[simple-genetic-algorithm|genetic algorithm]] keeps many candidates rather than one, which is a different answer to the same question that restarts and sideways moves answer: how to keep searching after the nearest local optimum.

## References

- Johnson, W. W., and Story, W. E. (1879). Notes on the "15" puzzle. *American Journal of Mathematics*, 2(4), 397–404.
- Russell, S., and Norvig, P. (2020). *Artificial Intelligence: A Modern Approach*, 4th ed., sections 3.5.2, 3.6, 4.1, and 4.1.1. Pearson.
- Sosič, R., and Gu, J. (1991). 3,000,000 queens in less than one minute. *ACM SIGART Bulletin*, 2(2), 22–24.
