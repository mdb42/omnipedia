---
title: Ranking Multi-Objective Optimizers with Pareto Optimality
summary: The paper I presented in CSC 742, Ibrahim, Bidgoli, Rahnamayan and Deb (2024), which ranks multi-objective optimizers by treating their quality-indicator scores as objectives and sorting runs into Pareto levels. The method, its Olympic, linear, exponential and adaptive ranking rules, its results on the CEC 2018 competition, a recomputation of its overall ranking, and a small worked example showing how one indicator can decide the outcome.
tags: evolutionary computation, multi-objective optimization, performance indicators, benchmarking, project
parent: multi-objective-optimization
---

Ibrahim, Bidgoli, Rahnamayan and Deb (arXiv, November 2024) rank multi-objective optimizers by treating each run's quality-indicator scores as objectives. They sort all runs into Pareto levels and turn each algorithm's counts per level into a ranking by an Olympic, linear, exponential or adaptive rule. On the ten entries of the CEC 2018 many-objective competition (15 MaF problems with 5, 10 and 15 objectives, 20 runs each, ten indicators), fastCAR ranks first under every rule and RPEA last; the competition's own two-indicator ranking had put fastCAR sixth. Our recomputation from the paper's level counts reproduces every rank in its overall table. The method needs no weights, but the choice of indicators acts as one: in our five-algorithm example, GD alone puts a narrow, well-converged algorithm first.

On the four constructed fronts of [[hypervolume-and-generational-distance|quality indicators for Pareto fronts]], the indicators split: the hypervolume prefers the clustered front B, while IGD prefers the shifted front C. A competition between optimizers still has to publish one ranking. Can many indicators be combined into one ranking without choosing weights for them? The paper presented here does it by sorting the optimizers' runs into Pareto levels over their indicator scores. The choice of indicators then does the work that weights would have done, as the article's last example shows.

For the paper presentation in CSC 742 I chose "A Novel Pareto-optimal Ranking Method for Comparing Multi-objective Optimization Algorithms" by Amin Ibrahim, Azam Asilian Bidgoli, Shahryar Rahnamayan, and Kalyanmoy Deb, posted to arXiv in November 2024 (Ibrahim, Bidgoli, Rahnamayan, and Deb, 2024). The paper addresses a problem that the course's material on [[hypervolume-and-generational-distance|quality indicators]] leaves open. Each indicator reduces a front to one number, different indicators reward different properties, and they often rank the same algorithms differently. The paper's answer is to apply the idea at the center of multi-objective optimization to the evaluation itself. Treat each indicator as an objective, and rank algorithms by [[pareto-dominance|Pareto dominance]] over their indicator scores.

The presentation followed the paper's structure: the motivation, the ten indicators the paper uses, the ranking procedure, its four ranking rules on the paper's small example, and the experiments on the 2018 CEC competition. This article covers the same ground from the paper itself, recomputes the paper's overall ranking from its published counts, and adds a small worked example of my own that shows where the method is sensitive.

{{video: _VlyEfDcHZs | My CSC 742 presentation of the paper: the motivation, the ten indicators, the ranking procedure and its four ranking rules, and the CEC 2018 experiments.}}

Here is the route. First comes the problem the paper addresses, and then its six-step method, sorted by hand on two small algorithms, X and Y. Next are the four rules that turn the sorted runs into a ranking, and a case where they disagree. Then the paper's experiments on the CEC 2018 competition and the method's limitations. Finally a worked example on five hypothetical algorithms shows how one indicator can decide the outcome. The article assumes the indicators defined in [[hypervolume-and-generational-distance|quality indicators for Pareto fronts]] and the non-dominated sorting of [[nsga-ii|NSGA-II]].

## The problem

A multi-objective optimizer returns a set of trade-offs, not a single value, so comparing two optimizers means comparing two sets. Quality indicators make the comparison numeric, and each captures some aspects of quality and misses others:

- generational distance sees only closeness to the true front;
- spacing sees only evenness;
- the hypervolume combines several properties but depends on a reference point.

Zitzler, Thiele, Laumanns, Fonseca, and Grunert da Fonseca (2003) proved that no finite set of unary indicators can, in general, establish that one approximation set is better than another. In practice studies report several indicators, and the rankings they imply can conflict.

Competitions need one ranking, so they combine indicators by a fixed rule. The 2018 CEC competition on many-objective optimization, whose data the paper uses, ranked the entries by the mean IGD and mean hypervolume on each problem. That gave 90 rankings, and each algorithm was scored by the sum of the reciprocals of its ranks (Ibrahim et al., 2024, Section V-E). The paper argues that two indicators capture too little. It also argues that existing techniques for merging indicators into one score are hard to design without distorting the individual indicators, and combine only two or three of them.

## The method

Suppose $A$ algorithms are compared on one test problem using $M$ indicators, with each algorithm run $R$ times. The procedure has six steps (Ibrahim et al., 2024, Section IV):

1. Choose $M$ performance indicators.
2. Run each algorithm $R$ times.
3. Score every run on all $M$ indicators, giving an $R \times M$ matrix per algorithm.
4. Stack the matrices into $A \times R$ points, each an $M$-dimensional vector of indicator values for one run.
5. Apply non-dominated sorting to the $A \times R$ vectors, after converting every indicator to minimization; an indicator where larger is better, such as the hypervolume, is replaced by its reciprocal or its negative.
6. Count how many of each algorithm's runs fall on each Pareto level, and rank the algorithms from these counts.

Step 5 is the [[nsga-ii|non-dominated sorting]] used by NSGA-II (Deb, Pratap, Agarwal, and Meyarivan, 2002), applied to runs rather than to candidate solutions. Level 1 holds the runs whose indicator vectors no other run dominates; level 2 holds those dominated only by level-1 runs; and so on. Step 6 produces an $A \times L$ count matrix, where $L$ is the number of levels and each row sums to $R$. For several problems, the paper sorts each problem separately and adds the count matrices level by level. Level 1 then means "on the first level of its own problem".

### The method at its smallest

Before the paper's own example, it helps to watch steps 3 to 6 on a case small enough to sort by hand. The case is mine, with numbers chosen to make a point rather than produced by any real optimizer. Two algorithms, X and Y, are each run four times. Each run is scored on two indicators, [[hypervolume-and-generational-distance|GD and IGD]], both to be minimized. Step 4 stacks the eight runs into eight two-dimensional points:

| Run | GD | IGD | Dominated by | Level |
|---|---|---|---|---|
| $x_1$ | 0.02 | 0.20 | none | 1 |
| $x_2$ | 0.20 | 0.03 | none | 1 |
| $x_3$ | 0.30 | 0.30 | $x_1, x_2, y_1, y_2, y_3, y_4$ | 3 |
| $x_4$ | 0.40 | 0.45 | every other run | 4 |
| $y_1$ | 0.08 | 0.08 | none | 1 |
| $y_2$ | 0.10 | 0.12 | $y_1$ | 2 |
| $y_3$ | 0.12 | 0.10 | $y_1$ | 2 |
| $y_4$ | 0.09 | 0.15 | $y_1$ | 2 |

Step 5 sorts them. No run is better than $x_1$ on GD, none is better than $x_2$ on IGD, and nothing is better than $y_1$ on both. So these three are mutually non-dominated and form level 1. Removing them leaves $y_2$, $y_3$ and $y_4$ undominated, since each is beaten only by $y_1$: $x_1$ has a worse IGD than each of them, $x_2$ a worse GD, and no one of the three is at least as good as another on both indicators. They form level 2. Then $x_3$, which every Y run beats on both indicators, forms level 3, and $x_4$, worse than $x_3$ on both, forms level 4.

{{figure: small-example.svg | The eight runs of X (circles) and Y (squares) in indicator space, both axes to be minimized. Each staircase bounds the region dominated by one level. Notice that X has two specialist runs on level 1, one excellent on GD and one on IGD, and two poor runs on levels 3 and 4, while Y has one run on level 1 and three close behind it on level 2.}}

Step 6 counts each algorithm's runs per level:

| | Level 1 | Level 2 | Level 3 | Level 4 |
|---|---|---|---|---|
| X | 2 | 0 | 1 | 1 |
| Y | 1 | 3 | 0 | 0 |

X has more runs on the first level, and Y has no run below the second. Which is better depends on how the levels are weighed, and that is the job of the ranking rules. The section after next returns to X and Y with all four rules.

### Four ranking rules

The count matrix must still be turned into a ranking. The paper's example has two algorithms, each with 31 runs:

| | Level 1 | Level 2 | Level 3 |
|---|---|---|---|
| $a_1$ | 20 | 10 | 1 |
| $a_2$ | 15 | 14 | 2 |

**Olympic.** Rank by the number of level-1 runs, like ordering countries by gold medals, and break ties with level 2, then level 3. Here $a_1$ wins, 20 to 15, although $a_2$ has more level-2 runs.

**Linear.** Weight level $l$ by $L - l + 1$, so with three levels the weights are 3, 2, 1, and rank by the weighted sum:

$$\text{Linear}(a_1) = 20 \cdot 3 + 10 \cdot 2 + 1 \cdot 1 = 81, \qquad \text{Linear}(a_2) = 15 \cdot 3 + 14 \cdot 2 + 2 \cdot 1 = 75.$$

**Exponential.** Weight level $l$ by $2^{-(l-1)}$, so each level counts half as much as the one above:

$$\text{Exp}(a_1) = 20 + 10 \cdot \tfrac{1}{2} + 1 \cdot \tfrac{1}{4} = 25.25, \qquad \text{Exp}(a_2) = 15 + 14 \cdot \tfrac{1}{2} + 2 \cdot \tfrac{1}{4} = 22.5.$$

The paper's prose lists the weights as $2^0, 2^{-1}, 2^{-3}, \dots$, but its equation and its example use $2^{-(l-1)}$, as here.

**Adaptive.** Let $CW(a, l)$ be the cumulative number of runs of algorithm $a$ on levels 1 to $l$, and $\mathrm{Total}(l)$ its sum over all algorithms. The score is each algorithm's share of the cumulative total, summed over levels:

$$\text{Adaptive}(a) = \sum_{l=1}^{L} \frac{CW(a, l)}{\mathrm{Total}(l)}.$$

The cumulative counts are $20, 30, 31$ for $a_1$ and $15, 29, 31$ for $a_2$, with totals $35, 59, 62$, so

$$\text{Adaptive}(a_1) = \tfrac{20}{35} + \tfrac{30}{59} + \tfrac{31}{62} = 1.58, \qquad \text{Adaptive}(a_2) = \tfrac{15}{35} + \tfrac{29}{59} + \tfrac{31}{62} = 1.42.$$

All four rules prefer $a_1$ here. They differ in how much the lower levels count:

- under the Olympic rule, nothing unless there is a tie;
- under the exponential rule, a little;
- under the linear rule, steadily.

### When the rules disagree

The paper's example is one where every rule agrees. X and Y, from the small example above, are one where they do not.

**Example (X against Y under the four rules).** Only the Olympic rule prefers X. X has two runs on level 1 to Y's one, but X's other two runs sit on levels 3 and 4, and Y's on level 2. With $L = 4$ levels, the linear weights are 4, 3, 2, 1 and the exponential weights $1, \tfrac{1}{2}, \tfrac{1}{4}, \tfrac{1}{8}$. The cumulative counts are $2, 2, 3, 4$ for X and $1, 4, 4, 4$ for Y, with totals $3, 6, 7, 8$. Rounded to four decimals:

| Rule | X | Y | Winner |
|---|---|---|---|
| Olympic (level-1 count) | 2 | 1 | X |
| Linear | $2 \cdot 4 + 0 \cdot 3 + 1 \cdot 2 + 1 \cdot 1 = 11$ | $1 \cdot 4 + 3 \cdot 3 = 13$ | Y |
| Exponential | $2 + 0 + \tfrac{1}{4} + \tfrac{1}{8} = 2.375$ | $1 + \tfrac{3}{2} = 2.5$ | Y |
| Adaptive | $\tfrac{2}{3} + \tfrac{2}{6} + \tfrac{3}{7} + \tfrac{4}{8} = 1.9286$ | $\tfrac{1}{3} + \tfrac{4}{6} + \tfrac{4}{7} + \tfrac{4}{8} = 2.0714$ | Y |

The Olympic rule rewards X's two specialist runs and ignores everything else, since the level-1 counts differ. The other three rules see that half of X's runs are poor and prefer Y's consistency. The average of the four ranks, the paper's recommended summary, puts Y first: Y's mean rank is $(2 + 1 + 1 + 1)/4 = 1.25$ and X's is 1.75. The same tension decides the middle of the paper's overall ranking, as the experiments below show. The script `tools/experiments/evolution/pareto_ranking.py` computes this example in its part 4.

The paper presents the method as free of parameters and scalable, since any number of algorithms, runs, and indicators can be included without new settings. It also presents it as applicable to any setting where several metrics must be combined into one ranking. The next section follows it on a real competition.

## The experiments

The paper ranks the ten algorithms entered in the 2018 IEEE CEC competition on many-objective optimization: AGE-II, AMPDEA, BCE-IBEA, CVEA3, fastCAR, HHcMOEA, KnEA, RPEA, RSEA, and RVEA. The problems were the 15 MaF benchmark problems (Cheng et al., 2017), with 5, 10, and 15 objectives. Every algorithm was run 20 times on each, with at most $\max(100{,}000, 10{,}000 \times D)$ evaluations for $D$ decision variables and a population of at most 240. Each run was scored on ten indicators: hypervolume, generational distance, IGD, two-set coverage, coverage over the Pareto front, the averaged Hausdorff distance $\Delta_p$, pure diversity, spacing, overall Pareto spread, and the distribution metric (Ibrahim et al., 2024, Section III).

**One problem at a time.** On 5-objective MaF1, sorting the 200 runs gave 7 levels. HHcMOEA had 19 of its 20 runs on level 1 and AGE-II 17, while RVEA's runs were scattered over all seven levels. On 15-objective MaF10, sorting gave 6 levels, and CVEA3 and HHcMOEA had all 20 runs on level 1. The rules mostly agreed, but not always. On 5-objective MaF1, AMPDEA was 10th by the Olympic rule and 9th by the other three. The counts show why: AMPDEA had the fewest level-1 runs, 4 against RVEA's 5, but none on the two lowest levels, where RVEA had 5. The Olympic rule also produced ties, such as three algorithms sharing first place on 15-objective MaF1.

**One number of objectives at a time.** Summing the counts over the 15 problems gives 300 runs per algorithm. At 10 objectives CVEA3 had the most level-1 runs, 274. At 15 objectives fastCAR had the most, 238, and ranked first under all four rules. HHcMOEA, with 232 level-1 runs, was second by the Olympic rule but sixth by the linear rule, because 40 of its runs sat on levels 6 to 12.

**Overall.** Summing over all 45 problem instances gives 900 runs per algorithm spread over at most 18 levels. FastCAR and HHcMOEA each had 747 runs on level 1. The Olympic rule separates them at level 2, where fastCAR had 83 and HHcMOEA 53.

{{figure: table-iv-levels.svg | Where each algorithm's 900 runs fall, from the level counts in the paper's Table IV, with the algorithms in order of their average rank (in parentheses). Each bar accumulates runs from level 1 at the left to level 18 at the right, and the number at the end is the runs on levels 7 to 18. The axis starts at 400 runs. Notice that fastCAR and HHcMOEA tie on level 1, but HHcMOEA has twice as many runs in the deep tail. AGE-II has more level-1 runs than KnEA and AMPDEA, which ranks it above them under the Olympic rule, but 63 of its runs lie on level 6 or below, against KnEA's 27 and AMPDEA's 7, which drops it to seventh under the linear and adaptive rules.}}

The overall ranks were:

| Rule | AGE-II | AMPDEA | BCE-IBEA | CVEA3 | fastCAR | HHcMOEA | KnEA | RPEA | RSEA | RVEA |
|---|---|---|---|---|---|---|---|---|---|---|
| Olympic | 5 | 7 | 4 | 3 | 1 | 2 | 6 | 10 | 8 | 9 |
| Linear | 7 | 5 | 2 | 4 | 1 | 3 | 6 | 10 | 8 | 9 |
| Exponential | 6 | 7 | 4 | 3 | 1 | 2 | 5 | 10 | 8 | 9 |
| Adaptive | 7 | 5 | 3 | 4 | 1 | 2 | 6 | 10 | 8 | 9 |
| Average | 7 | 6 | 3 | 4 | 1 | 2 | 5 | 10 | 8 | 9 |

The "Average" row ranks the algorithms by their mean rank under the four rules.

**The recomputation.** The paper's Table IV gives, for each algorithm, the number of its 900 runs on each of 18 levels. The script `pareto_ranking.py`, in its part 2, applies the four rules to those counts exactly as defined above. With $L = 18$, the linear weights run from 18 down to 1 and the exponential weights from 1 down to $2^{-17}$. The adaptive score sums 18 cumulative shares. The Olympic rule compares the level-1 counts and then, for the one tie, the level-2 counts. The scores, with the exponential ones rounded to three decimals and the adaptive ones to four, are:

| Algorithm | Level-1 runs | Linear | Exponential | Adaptive | Mean rank |
|---|---|---|---|---|---|
| fastCAR | 747 | 15,808 | 798.506 | 1.8491 | 1.00 |
| HHcMOEA | 747 | 15,669 | 783.750 | 1.8321 | 2.25 |
| BCE-IBEA | 618 | 15,677 | 712.945 | 1.8253 | 3.25 |
| CVEA3 | 619 | 15,660 | 713.656 | 1.8235 | 3.50 |
| KnEA | 595 | 15,506 | 693.184 | 1.8040 | 5.75 |
| AMPDEA | 571 | 15,608 | 684.641 | 1.8145 | 6.00 |
| AGE-II | 601 | 15,403 | 685.916 | 1.7918 | 6.25 |
| RSEA | 517 | 15,315 | 632.783 | 1.7763 | 8.00 |
| RVEA | 513 | 15,081 | 619.665 | 1.7487 | 9.00 |
| RPEA | 467 | 14,993 | 579.953 | 1.7347 | 10.00 |

Ranking each score column from largest to smallest, and the mean ranks from smallest to largest, reproduces every entry of the paper's Table V, shown above. The same calculation on the paper's counts for 15 objectives reproduces the ranks of HHcMOEA quoted earlier, second by the Olympic rule and sixth by the linear rule. The scores also show how close the middle of the table is. Under the linear rule, BCE-IBEA, HHcMOEA and CVEA3 lie within 17 points of one another out of more than 15,000, which is why HHcMOEA is third there and second everywhere else. AGE-II has more level-1 runs than KnEA and AMPDEA, but its linear and adaptive scores are lower than theirs, because its other runs sit lower. Fewer of them lie on levels 2 and 3 (186, against KnEA's 228 and AMPDEA's 263), and 63 lie on level 6 or below, 34 of them on level 6 alone, against KnEA's 27 and AMPDEA's 7.

The cumulative counts show where the difference arises. The linear score is the sum of an algorithm's cumulative counts over the 18 levels, since a run on level $l$ is counted once in each cumulative count from level $l$ to level 18, $L - l + 1$ times in all. AGE-II's cumulative count trails KnEA's at every level from 2 to 6, by up to 38 runs, and from level 7 on the two differ by at most 7. So AGE-II's 29 runs on level 7 or below, against KnEA's 23, explain almost none of its 103-point gap to KnEA; its runs on levels 2 to 6 explain it. Against AMPDEA, levels 7 to 18 account for 43 of the 205 points. The adaptive score splits the same way. Of AGE-II's difference of $-0.0122$ from KnEA, levels 1 to 6 contribute $-0.0140$ and levels 7 to 18 contribute $+0.0018$. Of its difference of $-0.0227$ from AMPDEA, they contribute $-0.0179$ and $-0.0048$.

FastCAR is first under every rule and RPEA last; the middle of the table moves by up to two places between rules. The paper reports average pairwise correlations between the rules' rankings of 0.947 for Olympic, 0.923 for linear, 0.956 for exponential, and 0.960 for adaptive. It recommends the average rank across the four rules, or the adaptive rule when only one is wanted. The main reason is that the adaptive ranking agreed most closely with the other three.

**Against the competition.** To compare like with like, the paper also ranked the algorithms using only the hypervolume and IGD, the competition's two indicators:

| | AGE-II | AMPDEA | BCE-IBEA | CVEA3 | fastCAR | HHcMOEA | KnEA | RPEA | RSEA | RVEA |
|---|---|---|---|---|---|---|---|---|---|---|
| Competition (HV and IGD) | 5 | 2 | 3 | 1 | 6 | 8 | 7 | 10 | 4 | 9 |
| Method, HV and IGD, average rank | 4 | 2 | 3 | 1 | 5 | 9 | 7 | 10 | 5 | 8 |
| Method, ten indicators, average rank | 7 | 6 | 3 | 4 | 1 | 2 | 5 | 10 | 8 | 9 |

With the same two indicators, the method and the competition agree closely: CVEA3 first, AMPDEA second, RPEA last, and no algorithm more than one place apart. With ten indicators the picture changes. FastCAR moves from sixth to first, HHcMOEA from eighth to second, and AMPDEA from second to sixth. The paper reads this as evidence that two indicators miss aspects of performance that the other eight capture.

Adding indicators changed the winner. The next section sets out what else the choice of indicators can change.

## Limitations

The paper names two limitations itself. First, the ranking depends on which indicators are chosen, and they should be chosen to match the goal of the comparison. Second, the method could be exploited by an algorithm customized to excel on one indicator, which would then reach the top under Pareto dominance: a run that is strictly best on any single indicator cannot be dominated. As a remedy, the paper suggests replacing Pareto dominance with a relation it calls ε-dominance, taken from Kang et al. (2007). Under it, one run dominates another if it is better on more indicators than it is worse on, and its vector of indicator values has the smaller norm.

Several further points follow from the definitions, and are my own observations rather than the paper's:

- **More indicators mean coarser levels.** With ten indicators, a run is dominated only if another run is at least as good on all ten, which becomes less likely with every indicator added. Summing the paper's Table IV, 5,995 of the 9,000 runs, two thirds, sit on level 1 of their problem. The rankings are decided largely by how many runs fall off level 1, not by the order among the runs that stay on it.
- **No account of uncertainty.** The method produces ranks but no measure of how likely they are to change with another 20 runs. A difference of a few level-1 runs between two algorithms may not be meaningful, and the paper does not test it. Indicator values over repeated runs are samples, and comparing them calls for the kind of tests discussed in [[significance-testing|significance testing]].
- **Indicators that overlap.** The ten indicators are not independent. The averaged Hausdorff distance $\Delta_p$, as the paper defines it, is the larger of GD and IGD, and the paper classes five of the ten as measuring diversity alone. Pareto dominance gives no weights, but the choice of which aspects to measure, and how many times, acts as one.
- **A constant term.** In the adaptive score, the last term is the same for every algorithm, since every algorithm has all $R$ of its runs on some level: $R / (A R) = 1 / A$. In the paper's example it is $31/62$ for both. It shifts the scores without affecting the ranks.
- **A binary indicator as a unary score.** Two-set coverage $C(A, B)$ compares two sets, and the paper does not say how it was reduced to one value per run.
- **Level counts across problems.** Adding counts level by level treats level 2 of a problem with 3 levels the same as level 2 of a problem with 12, although the first is close to the bottom and the second close to the top.

The exploit the paper warns of needs no deliberate customization, as the next section shows.

## A worked example

To see the method at work on a case where the answer is known, the script `tools/experiments/evolution/pareto_ranking.py` in the site repository creates five hypothetical algorithms on a two-objective problem whose true front is the line $f_1 + f_2 = 1$. Each run produces ten points of the form $(x + o, 1 - x + o)$, a point on the front at $f_1 = x$ moved back by $o$ in both objectives, and keeps the non-dominated ones. Each run is scored on five indicators from [[hypervolume-and-generational-distance|quality indicators for Pareto fronts]]: hypervolume with reference point $(1.1, 1.1)$, GD, IGD, spacing, and the spread $\Delta$. Each algorithm is run ten times, with the random generator seeded at 2024. The five generators are:

- **Narrow:** $x$ uniform on a random window of width 0.3, $o = \lvert N(0, 0.005) \rvert$; close to the front but covering a third of it.
- **Wide:** $x$ evenly spaced from 0 to 1 with $N(0, 0.02)$ jitter, clipped to $[0, 1]$, $o = 0.06 + \lvert N(0, 0.02) \rvert$; even coverage, well behind the front.
- **Random:** $x$ uniform on $[0, 1]$, $o = \lvert N(0, 0.02) \rvert$; close and covering the front, unevenly spaced.
- **Erratic:** $x$ evenly spaced with $N(0, 0.01)$ jitter; on each run, with probability one half, $o = 0.005 + \lvert N(0, 0.005) \rvert$, otherwise $o = 0.12 + \lvert N(0, 0.005) \rvert$.
- **Weak:** $x$ uniform on $[0.2, 0.8]$, $o = 0.10 + \lvert N(0, 0.02) \rvert$; behind the front and covering its middle.

{{figure: example-runs.svg | The five hypothetical algorithms in objective space. Large markers are each algorithm's first run, small faint markers its other nine. Notice that Narrow hugs the front but covers only a stretch of it, Wide and Weak stay behind it, Random covers it unevenly, and Erratic's runs are either on the front or well behind it.}}

The median indicator values over the ten runs were:

| | HV | GD | IGD | SP | Δ |
|---|---|---|---|---|---|
| Narrow | 0.4605 | 0.0063 | 0.2384 | 0.0342 | 0.9033 |
| Wide | 0.4958 | 0.1044 | 0.1142 | 0.0377 | 0.2993 |
| Random | 0.5860 | 0.0215 | 0.0717 | 0.0908 | 0.6694 |
| Erratic | 0.5173 | 0.0945 | 0.1118 | 0.0196 | 0.2191 |
| Weak | 0.3898 | 0.1619 | 0.2082 | 0.0532 | 0.7746 |

Random has the best hypervolume and IGD, the two indicators that combine closeness and coverage. Narrow is worst on IGD and Δ and fourth on hypervolume.

**Example (where the method ranks Narrow).** The Pareto-optimal method ranks Narrow first. Non-dominated sorting of the 50 runs on all five indicators gave six levels:

| | L1 | L2 | L3 | L4 | L5 | L6 |
|---|---|---|---|---|---|---|
| Narrow | 4 | 6 | 0 | 0 | 0 | 0 |
| Wide | 0 | 3 | 3 | 2 | 2 | 0 |
| Random | 0 | 0 | 3 | 6 | 1 | 0 |
| Erratic | 2 | 3 | 3 | 2 | 0 | 0 |
| Weak | 0 | 0 | 1 | 2 | 5 | 2 |

With six levels, the linear weights run from 6 down to 1. The scores, with the exponential and adaptive ones rounded to four decimals, are:

| | Linear | Exponential | Adaptive |
|---|---|---|---|
| Narrow | 54 | 7.0000 | 2.2377 |
| Erratic | 45 | 4.5000 | 1.5552 |
| Wide | 37 | 2.6250 | 0.9893 |
| Random | 32 | 1.5625 | 0.7405 |
| Weak | 22 | 0.8750 | 0.4774 |

All four rules agree on Narrow, Erratic, Wide, Random, Weak, in that order. Ranking by each indicator alone, using the mean over the ten runs as the competition did, gives quite different orders:

| Ranked by | Narrow | Wide | Random | Erratic | Weak |
|---|---|---|---|---|---|
| Pareto-optimal method (all rules) | 1 | 3 | 4 | 2 | 5 |
| HV | 4 | 3 | 1 | 2 | 5 |
| GD | 1 | 4 | 2 | 3 | 5 |
| IGD | 5 | 3 | 1 | 2 | 4 |
| SP | 2 | 3 | 5 | 1 | 4 |
| Δ | 5 | 2 | 3 | 1 | 4 |

The reason Narrow comes first is GD. Narrow's largest GD over its ten runs, 0.0081, is smaller than the smallest GD of any run by any other algorithm, 0.0121. A run of another algorithm can dominate a Narrow run only by being no worse on every indicator, including GD. So no Narrow run is dominated by another algorithm's run. Only other Narrow runs can dominate a Narrow run, and in this sample that puts four of them on level 1 and the other six on level 2. This is the exploit the paper warns of, produced here without any tuning, by an algorithm that simply converges to a small part of the front. Removing GD and sorting on the other four indicators moves Narrow to third and Erratic to first, under all four rules.

{{figure: indicator-space.svg | Two projections of the fifty runs' indicator vectors. Left: GD against IGD. Notice that every Narrow run lies to the left of every other run, so no other algorithm's run can be at least as good on GD, and none can dominate a Narrow run, however poor its IGD. Right: hypervolume against IGD, the competition's two indicators. The runs lie roughly along one curve, because both indicators reward closeness and coverage together, so sorting on these two alone gives 29 levels, nearly a total order, with Erratic's best runs on the first three.}}

Random, the best algorithm by the two indicators that measure closeness and coverage together, ranks fourth. Every one of its ten runs is dominated by at least one of Erratic's runs, which is better on all five indicators at once. Erratic's own five poor runs are in turn dominated by runs of Wide. With only the hypervolume and IGD, the competition's two indicators, the sort gives 29 levels, nearly a total order of the 50 runs. Random then rises to second under three rules, behind Erratic, and to first under the linear rule.

The example illustrates the method's character rather than refuting it. The Pareto-optimal ranking rewards being excellent in some respect, measured by some indicator, and the indicators chosen define the respects. That is its intended behavior, and it means that the choice of indicators carries the weight that explicit weights would otherwise carry.

## What we have learned

The Pareto-optimal ranking method applies non-dominated sorting to runs instead of solutions, with each run's indicator values as its objectives. The counts of runs per level are then turned into a ranking by one of four rules, which can disagree, as they do on X and Y. On the CEC 2018 competition, ranking on ten indicators instead of the competition's two moved fastCAR from sixth to first. Without weights, the indicators themselves decide what counts: in the worked example, a single indicator, GD, put Narrow first. This closes the topic. Its algorithms, and the indicators used to judge them, all work on solutions that are vectors of fixed length.

The next topic, [[genetic-programming|genetic programming]], evolves programs, whose size and shape are not known in advance. It begins with [[program-trees-in-genetic-programming|program trees]].

## References

- Cheng, R., Li, M., Tian, Y., Zhang, X., Yang, S., Jin, Y., and Yao, X. (2017). A benchmark test suite for evolutionary many-objective optimization. *Complex & Intelligent Systems*, 3(1), 67–81.
- Deb, K., Pratap, A., Agarwal, S., and Meyarivan, T. (2002). A fast and elitist multiobjective genetic algorithm: NSGA-II. *IEEE Transactions on Evolutionary Computation*, 6(2), 182–197.
- Ibrahim, A., Bidgoli, A. A., Rahnamayan, S., and Deb, K. (2024). A novel Pareto-optimal ranking method for comparing multi-objective optimization algorithms. arXiv preprint arXiv:2411.17999.
- Kang, Z., Kang, L., Zou, X., Liu, M., Li, C., Yang, M., Li, Y., Chen, Y., and Zeng, S. (2007). A new evolutionary decision theory for many-objective optimization problems. In *Advances in Computation and Intelligence (ISICA 2007)*, Lecture Notes in Computer Science 4683, 1–11. Springer.
- Zitzler, E., Thiele, L., Laumanns, M., Fonseca, C. M., and Grunert da Fonseca, V. (2003). Performance assessment of multiobjective optimizers: An analysis and review. *IEEE Transactions on Evolutionary Computation*, 7(2), 117–132.
