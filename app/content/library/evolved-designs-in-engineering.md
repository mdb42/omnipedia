---
title: Evolved Designs in Engineering
summary: Engineering artifacts designed by evolutionary search and what made each possible. The NASA ST5 antenna, Keane's vibration-isolating satellite booms, Thompson's FPGA tone discriminator, university timetabling at Napier, wing and compressor-blade optimization, and an honest account of where evolutionary methods are and are not the right tool, with surrogate-assisted evolution, Bayesian optimization, and a small budget experiment.
tags: evolutionary computation, engineering design, evolvable hardware, scheduling, surrogate models, Bayesian optimization
parent: evolutionary-computing-frontiers
---

Evolutionary search has produced engineering designs that were built and used, and in each case engineers chose the representation and wrote the requirements into the fitness function. NASA's evolved ST5 X-band antenna flew on three spacecraft; on a mock-up, two evolved antennas reached 93% efficiency against 38% for two conventional ones. Keane's irregular truss booms isolated vibration in scale models. Thompson's evolved FPGA tone discriminator worked fully only at the temperatures and on the chip region it was evolved on. Evolution fits when an evaluator is trusted, gradients unhelpful and thousands of evaluations affordable. In our seeded budget experiment (30 runs, five variables), Bayesian optimization beat a (1+1) evolution strategy on a smooth ellipsoid (medians 0.716 against 8.05 after 100 evaluations), but on Rastrigin's function the two nearly tied.

In March 2006 three small NASA spacecraft were launched carrying an X-band antenna that no engineer had drawn. It was a bent wire of irregular shape, small enough to fit in a cylinder 15 cm across. An [[what-is-evolutionary-computation|evolutionary algorithm]] had found it by searching a space of wire shapes, each one scored by an electromagnetic simulator. The antenna is the best-known evolved artifact in engineering, but it is not the only one. This article records the cases in which evolutionary search produced designs that were built and used, and sets out when it is the right tool for an engineer.

An **evolved design** here means an artifact whose form was chosen by evolutionary search, with every candidate scored by an automatic evaluator: a simulator, a model or a measurement on hardware. The engineers still choose what kind of thing is searched and how it is scored. The previous article, [[evolutionary-robotics|evolutionary robotics]], met this division of labor in robots. The topic's thread, that evolution optimizes what is measured, runs through every case here.

First we take apart the ST5 antenna, the article's running example: its requirements, its fitness function and a worked penalty. Then we look at four more cases, from booms tested as scale models to wings evaluated only in a flow solver. Finally we ask where evolutionary methods sit among the tools engineers actually use, and test the answer with a small budget experiment.

## The ST5 antenna

NASA's Space Technology 5 (ST5) mission flew three micro-satellites to test new technologies while measuring the magnetosphere. Each was about 53 cm across and weighed 25 kg when fueled. Each carried two antennas, one on top and one on the bottom. The original requirements were set for a highly elliptical orbit (Hornby, Globus, Linden, and Lohn, 2006). They covered gain at angles θ from 40° to 80°, the voltage standing wave ratio (VSWR, a measure of impedance mismatch), impedance, mass and size; the table below gives every value.

A note on the angle. Hornby and colleagues write θ and call these angles elevations. They also state, as we will see, that the four-arm design has a null at the zenith that rules it out for a later requirement at small θ. That indicates θ is measured from the zenith, so θ = 0° points straight up, and we read it that way throughout.

The team did not let evolution search all possible antennas. Engineers chose the class first: monopole wire antennas. Two evolutionary algorithms were used. One searched a fixed-length vector of real-valued parameters. The other used a tree-structured generative representation, in which each node is a construction operator such as "add a wire of this length" or "rotate by this angle about an axis", and executing the tree draws the antenna (Hornby, Lohn, and Linden, 2011). For the original requirements the search was restricted to four identical arms, each rotated 90° from its neighbors, so that only one arm had to be evolved. Fitness multiplied three penalty terms, and the algorithm minimized the product:

- a term for VSWR;
- a term for gain error;
- the number of sampled directions in which gain fell below the minimum.

The best design, ST5-3-10, met the requirements and was on track to fly.

Then the launch vehicle changed. It put the spacecraft in a much lower orbit and added a requirement of at least −5 dBic at θ from 0° to 40°, the cone around the zenith. The four-arm symmetric design has a null at the zenith, so it could not meet the new requirement. The team made three changes:

- the representation became a single, non-branching arm (branching designs had also proved hard to fabricate precisely);
- the outlier term was replaced by one that rewarded a gain pattern smooth in azimuth, since the spacecraft spin at about 40 revolutions per minute;
- the gain penalty was rewritten with separate targets and weights for each elevation band.

In less than a month they evolved a new design, ST5-33-142-7. Its compliance was confirmed in an anechoic chamber at NASA Goddard Space Flight Center. It flew on the mission launched on 22 March 2006, and the designers describe it as the first computer-evolved antenna deployed for any application (Hornby, Globus, Linden, and Lohn, 2006; Hornby, Lohn, and Linden, 2011).

Notice that the search algorithm stayed; the representation and the fitness function were rewritten. The fitness function is where the engineers' knowledge went, so we look at it closely.

### The design problem in numbers

Set side by side, the requirements show how much of the problem was fixed before evolution started (Hornby, Globus, Linden, and Lohn, 2006, §II):

| Requirement | Original orbit | After the orbit changed |
|---|---|---|
| Gain, right-hand circular polarization | ≥ 0 dBic for 40° ≤ θ ≤ 80°, all azimuths | also ≥ −5 dBic for 0° ≤ θ ≤ 40° |
| VSWR at the transmit frequency, 8470 MHz | < 1.2 | unchanged |
| VSWR at the receive frequency, 7209.125 MHz | < 1.5 | unchanged |
| Input impedance | 50 Ω at both frequencies | unchanged |
| Mass | < 165 g | unchanged |
| Size | inside a cylinder 15.24 cm in diameter and height | unchanged |
| Antenna class searched | monopole wire, four identical arms 90° apart | monopole wire, one non-branching arm |
| Fitness, minimized | VSWR term × gain-error term × outlier count | VSWR term × gain-error term × smoothness term |

The table separates what the engineers decided from what evolution decided:

- the frequencies, impedance, mass and envelope came from the mission;
- the antenna class, the symmetry and the form of the fitness function came from the antenna designers;
- only the shape of the wire inside those limits came from search.

How did the designers turn "good gain" into a number the search could minimize? The revised gain term shows how engineering judgment was written into the fitness function. Here is the idea. Each sampled direction pays a penalty that is zero above a target, grows gently below it, and grows steeply below a lower outlier level. A weight says how much that direction matters.

**The formal version.** Gain was computed every 5° in θ and in azimuth $\phi$. Let $i$ be the elevation index, so $\theta = 5i°$ with $i = 0, \dots, 18$, and let $g$ be the computed gain at one sample direction. The paper gives the penalty as (Hornby, Globus, Linden, and Lohn, 2006, §II.B)

$$\text{penalty}_i(g) = w_i \times \begin{cases} 0 & g \ge t_i, \\ t_i - g & o_i \le g < t_i, \\ (t_i - o_i) + 3\,(o_i - g) & g < o_i, \end{cases}$$

where $t_i$ is a target gain, $o_i$ an outlier level below it, and $w_i$ a weight. The levels depend on the angle:

- for $i = 0$ to 16 ($\theta$ up to 80°), $t_i = 2.0$ dBic and $o_i = 0.0$ dBic;
- for $i = 17$ and 18 ($\theta = 85°$ and 90°, near the horizon on our reading of θ), $t_i = -3.0$ and $o_i = -5.0$.

Two design choices are visible in these numbers. The target sits 2 dB above the original 0 dBic requirement, so a design is pushed to keep a margin. Below the outlier level the penalty grows three times as fast, so a single deep gap costs more than a uniform shortfall of the same total. The weights $w_i$ differ by band and by angle:

| θ (index $i$) | Weight, low band | Weight, high band |
|---|---|---|
| 0° to 35° (0 to 7) | 0.1 | 0.4 |
| 40° to 60° (8 to 12) | 1.0 | 3.0 |
| 65° (13) | 1.0 | 3.5 |
| 70° (14) | 1.0 | 4.0 |
| 75° (15) | 1.0 | 3.5 |
| 80° (16) | 1.0 | 3.0 |
| 85° and 90° (17, 18) | 0.05 | 0.2 |

The heaviest weights fall on 40° to 80°, the band of the original requirement, and peak at 70° in the high band. The gain term of the fitness is the sum of these penalties over all sampled directions.

A worked case makes the shape concrete. Take θ = 70° in the high band, where $w = 4.0$:

- a computed gain of 2.5 dBic is above the target and costs nothing;
- 1.0 dBic meets the 0 dBic requirement but misses the target, and costs $4.0 \times (2.0 - 1.0) = 4.0$;
- −1.0 dBic violates the requirement and costs $4.0 \times ((2.0 - 0.0) + 3 \times (0.0 + 1.0)) = 20.0$.

These values are computed by `tools/figures/evolved-designs-in-engineering.py`.

**Example (the same gain near the horizon).** A gain of −1.0 dBic at θ = 85°, also in the high band, costs nothing, against the 20.0 it costs at 70°. At θ = 85° the target is −3.0 dBic, and −1.0 dBic is above it, so the first case of the formula applies. A gain that is a serious violation in the band the mission cares about is free near the horizon.

{{figure: st5-penalty.svg | The revised ST5 gain penalty for one sample direction, as a function of the computed gain, for three elevation angles and bands. Notice the three regimes: zero above the 2 dBic target, a slope equal to the weight between the target and the 0 dBic outlier level, and three times that slope below the outlier level. Compare the lines to see how the weight sets how much each direction matters, from 4.0 at θ = 70° in the high band to 0.4 at θ = 15°.}}

Why reward smoothness, the third term? The reason is physical. The spacecraft spin at about 40 revolutions per minute, so a gain pattern that varies around the azimuth produces a signal that fluctuates with every turn. The smoothness term is a weighted sum, over elevations, of the standard deviation of the gain around the azimuth. It uses the same weights as the gain penalty (Hornby, Globus, Linden, and Lohn, 2006, §II.B).

The VSWR term was kept from the original system. Its pressure is graded (Hornby, Globus, Linden, and Lohn, 2006, §II.A):

- strong while the VSWR is above the required 1.2 (transmit) and 1.5 (receive);
- reduced below 1.15 and 1.25;
- none for going below 1.1.

That graded shape, like the target and outlier levels of the gain term, encodes the designers' view of how much margin is worth having. When the requirements changed, the fitness function was the part of the system the authors changed, not the search algorithm.

Was the evolved antenna actually better than a conventional one? The comparison is part of the record. The mission had hired a contractor, who produced a quadrifilar helix antenna. On a spacecraft mock-up, two contractor antennas achieved 38% efficiency, one of each achieved 80%, and two evolved antennas achieved 93%. The evolved antenna needed no phasing circuit. It took about three person-months to design and fabricate, against about five for the conventional one. The authors attribute the speed of the redesign to "minimal changes" to their evolutionary system, "mostly in the fitness function" (Hornby, Globus, Linden, and Lohn, 2006, §§II and II.C). [[limits-of-the-evolutionary-metaphor|The limits of the evolutionary metaphor]] uses the same project to make that point about where engineering knowledge lives.

The next two cases are evolved designs that were also built and tested.

## Satellite booms with unusual geometry

Keane (1995) applied a [[genetic-algorithms|genetic algorithm]] to a problem in passive vibration control. A truss built from beams, of the kind used for satellite booms, transmits vibration from one end to the other. That matters when sensitive instruments sit at the far end. Engineers usually build such trusses from a regular, repeating geometry. Keane let a genetic algorithm move the joints of a two-dimensional truss instead. Each design was scored by the band-averaged vibrational energy transmitted along it, computed with a purpose-built energy-flow analysis.

The optimized geometry was irregular, unlike a standard truss. Keane's summary of the project gives the scale of the predicted effect. For a two-dimensional truss of 40 beams, 4,500 design evaluations over 18 generations reduced the predicted vibrational energy transmission by 60 dB over a 100 Hz band (Keane, n.d.).

A prediction is not a structure, so the design was then built. Keane and Bright (1996) tested scale models of the optimized and the regular structures. The models behaved somewhat differently from the predictions but showed the same broadband vibration isolation in practice. Keane and Brown (1996) extended the method to a three-dimensional boom. They again started from a regular repeating design and let the genetic algorithm change the three-dimensional coordinates of its joints to minimize band-averaged noise transmission. According to Keane's summary of the project, the improvements came from geometry alone, with no weight penalty and only passive means. The price was a structure that would be harder to build and deploy in space than a conventional one (Keane, n.d.).

The booms show a cost that the fitness function did not see: ease of construction was not measured, so evolution did not protect it. The next case pushes that point much further.

## An evolved circuit that used the physics of its chip

Thompson (1997) evolved a circuit directly on a reconfigurable chip. He called the approach **intrinsic** hardware evolution: every fitness evaluation configured a real field-programmable gate array (FPGA) and measured what it did. The evaluator was no longer a model of the hardware but the hardware itself. The chip was a Xilinx XC6216. A 10 × 10 corner of its 64 × 64 array of cells was used, configured by an 1800-bit genome.

The task was to distinguish square waves of about 1 kHz and 10 kHz. The circuit had to output a steady high voltage for one tone and low for the other, with no clock and no external components. Each cell switches in a few nanoseconds, so the circuit had to discriminate periods five orders of magnitude longer than its own delays. Many people, Thompson wrote, thought this impossible.

The algorithm was an ordinary generational genetic algorithm:

- population 50, with elitism;
- linear rank-based selection;
- single-point crossover with probability 0.7;
- per-bit mutation set to give an expected 2.7 mutations per genome.

Fitness was measured with an analog integrator over five 500 ms bursts of each tone in random order. It was the difference between the average output voltages for the two tones. An earlier fitness that checked only whether the output was above or below the logic threshold had failed. The graded measure gave evolution a path of small improvements. Behavior that looked perfect on an oscilloscope appeared at about generation 3,500. The last glitches disappeared at about generation 4,100, and the run continued to generation 5,000 without visible change.

The finished circuit is the reason the experiment is remembered. A search for the largest set of cells that could be clamped to constant values without changing the behavior left a functional core of only 32 of the 100 cells. Some of those 32 had no connected path to the output, yet clamping them degraded performance. They must have influenced the circuit through some route other than the normal wiring, probably the power supply or electromagnetic coupling between neighbors.

**Example (outside the conditions of evolution).** The circuit was evolved on one region of one chip, and it experienced a range of only about 10 °C during the run. Run hotter or colder, or moved elsewhere on the chip, it performed worse (Thompson, 1997): it worked perfectly over the temperatures it had experienced during evolution and degraded outside them, at 23.5 °C and 43.0 °C. Moved to a different 10 × 10 region of the same chip, the previously best individual lost about 7% of its fitness. Another individual in the final population was within 0.1% of perfect there, though, and 100 further generations restored perfect behavior. The fitness function never measured robustness to temperature or position, so evolution had no reason to provide it.

The paper did not test the circuit on other chips. Thompson proposed evaluating future circuits on about ten chips at different temperatures and supply voltages, so that evolution would be rewarded for robustness. The experiment was a demonstration, not a product, and its lesson cuts both ways. Unconstrained evolution used resources that conventional design rules out, and for the same reason its result was tied to the conditions it was evolved in. [[surprising-creativity-of-digital-evolution|The surprising creativity of digital evolution]] places it among other unexpected evolved solutions.

Evolution has also designed plans rather than objects.

## Timetabling and scheduling

Timetabling is a natural fit for evolutionary methods, for three reasons:

- candidate timetables are easy to score against many soft constraints at once;
- the search space is discrete and enormous;
- an approximate answer that satisfies every hard constraint is useful.

Napier University in Edinburgh used an evolutionary timetabler developed by its own computing department. Paechter, Rankin, Cumming, and Fogarty (1998) describe extending their evolutionary algorithm to timetable the classes of an entire university. A contemporary news report described the problem it took on (*Times Higher Education*, 1998). There were 2,067 classes involving 669 lecturers and 978 student groups, to be placed in 45 time slots and 183 rooms. Timetables were scored against 12 qualities, including limiting movement between campuses and giving each lecturer a day free of teaching.

Scheduling more generally has a long evolutionary literature, reviewed by Hart, Ross, and Corne (2005). Two cases elsewhere on this site belong here. The course's [[genetic-algorithm-bin-packing|bin-packing assignment]] used a genetic algorithm on a packing problem. AlphaEvolve's most widely reported result is a heuristic for scheduling jobs in Google's data centers. The authors report that it recovers on average 0.7% of fleet-wide compute resources (see [[alphaevolve-llm-guided-evolution|AlphaEvolve and LLM-guided evolution]]).

So far the evaluators were cheap enough to call thousands of times. In the next case each evaluation is a large flow simulation, and parallel computers pay for it.

## Wings and compressor blades

Aerodynamic design was an early target for multi-objective evolutionary algorithms, because wings and blades trade several goals against each other. Obayashi, Sasaki, Takeguchi, and Hirose (2000) optimized a wing for a supersonic transport with a multi-objective genetic algorithm. Three objectives were minimized:

- drag at supersonic cruise;
- drag at transonic cruise;
- the bending moment at the wing root at supersonic cruise.

The wing had 66 design variables. Supersonic performance came from an Euler flow code and transonic performance from a potential-flow code. The evaluations ran in parallel on 32 processing elements of an NEC SX-4. Analysis of the resulting [[pareto-dominance|Pareto front]] suggested, in the authors' words, a renewed interest in the arrow-wing planform.

Oyama, Liou, and Obayashi (2004) redesigned NASA rotor 67, a transonic axial compressor rotor widely used as a test case. They used a real-coded genetic algorithm and a three-dimensional Navier–Stokes solver, run in parallel on an SGI Origin 2000. The redesigned blade increased the computed adiabatic efficiency by 2% over the original, at the design condition and across the operating range.

Both studies report computed results: the improvements are those predicted by the flow solvers. They show that evolutionary search can drive high-fidelity solvers on realistic design problems when enough parallel computation is available. The [[multi-objective-evolutionary-algorithms|multi-objective evolutionary algorithms]] used in such work give designers a set of trade-offs to choose from rather than a single answer.

Five cases, each a success on its own terms. They do not make evolution the engineer's default optimizer, for the reasons the next section gives.

## Where evolutionary methods are and are not the tool of choice

A tempting reading is that if evolution designed a flight antenna, it should be the first thing to try on any design problem. It is not. The cases above share a profile, and the profile is what made evolution a good choice:

- an automatic evaluator that engineers trusted;
- a representation chosen with domain knowledge (monopole wires, joint coordinates, cell configurations);
- a search space where gradients were unavailable or unhelpful;
- enough evaluations to spare: thousands at least.

When those conditions fail, other methods usually do better. Two failures are common.

**When gradients are available.** Aerodynamic shape optimization with many design variables is dominated by gradient-based methods. Jameson (1988) showed how to compute the gradient of an aerodynamic objective with respect to every shape variable by solving one additional adjoint equation. The cost is comparable to one flow solution, regardless of the number of variables. An evolutionary algorithm cannot compete with that on a smooth problem with hundreds of variables. Its strength is in problems with many local optima, discrete choices, several objectives, or no usable derivatives.

**When evaluations are expensive.** A typical evolutionary run needs thousands of evaluations. When each one is a high-fidelity simulation taking hours, or a physical experiment, that budget is unavailable. **Bayesian optimization** is built for this case. It fits a probabilistic model of the objective, classically a Gaussian process, to the evaluations made so far. It then chooses each new point by maximizing a criterion such as **expected improvement**, which balances the predicted value against the model's uncertainty. Jones, Schonlau, and Welch (1998) gave the method its standard form for engineering under the name Efficient Global Optimization.

A public benchmark shows the gap. The black-box optimization challenge held at NeurIPS 2020 compared optimizers on machine-learning hyperparameter problems with a budget of 16 batches of 8 evaluations. Among the baseline packages, those based on Bayesian optimization and other surrogate models scored highest. Turner and colleagues (2021) found the evolutionary baselines (pycma, an implementation of CMA-ES, and OpenTuner) "clearly not competitive" with them, scoring little better than random search. Evolutionary methods appeared in the winning approaches only as components. Two of the top ten submissions switched to differential evolution for their final batches to refine the best point found.

**Surrogate-assisted evolution.** The two families meet in surrogate-assisted evolutionary computation, reviewed by Jin (2011). A cheap approximate model replaces many of the expensive evaluations inside an evolutionary algorithm. The central difficulty is **model management**: deciding which individuals, or which generations, are evaluated with the true function. The aim is for the model to guide the search without leading it to optima of the model rather than of the problem. Common surrogates include Gaussian-process (kriging) models, radial basis functions and neural networks.

**Where evolutionary methods remain strong.** Evolutionary methods are among the first tools to try in four settings:

- combinatorial problems such as timetabling and packing;
- multi-objective design where a Pareto front is wanted;
- noisy or discontinuous objectives with a moderate number of continuous variables, where [[cma-es|CMA-ES]] is a strong default;
- open-ended representations such as the ST5 antenna's construction trees.

They also parallelize trivially, as [[master-slave-parallel-evaluation|master-slave parallel evaluation]] describes. That is how the aerodynamic studies above made thousands of flow solutions affordable.

### A budget experiment

A small experiment, `tools/experiments/evolution/budget_bo_vs_es.py` in the site repository, shows how much the budget matters. Three methods minimize two functions of five variables on $[-5, 5]^5$. Both are shifted so that the minimum, 0, is at $s = (1.3, -0.7, 2.1, -1.9, 0.4)$. Write $z = x - s$ for the offset from the minimum. Then:

- the **ellipsoid** $\sum_{i=1}^{5} 10^{(i-1)/2} z_i^2$ is smooth and unimodal, with weights differing by a factor of 100;
- **Rastrigin's function** $50 + \sum_{i=1}^{5} (z_i^2 - 10\cos 2\pi z_i)$ has a regular grid of local minima.

The three methods are:

- random search;
- a (1+1) [[evolution-strategies|evolution strategy]] whose step size grows by a factor $e^{1/3}$ after each success and shrinks by $e^{-1/12}$ after each failure, which holds the success rate near one fifth: with success rate $p$, the logarithm of the step size changes on average by $p/3 - (1 - p)/12$ per step, which is zero exactly when $4p = 1 - p$, that is $p = 1/5$. That makes one fifth the balance point. The step size is drawn toward it when larger steps succeed less often: a step size whose success rate is above one fifth then grows, and one below it shrinks. This page does not show that premise for its two test functions. [[one-fifth-success-rule|The one-fifth success rule]] cites it for the sphere model, where the success probability $1 - \Phi(\sigma^*/2)$ falls as the normalized step size $\sigma^*$ grows;
- Bayesian optimization with a Gaussian process (an isotropic Matérn-5/2 kernel whose length scale is chosen by marginal likelihood) and expected improvement, starting from 5 random points.

The script specifies every detail. Each method had 30 seeded runs.

**Example (the order after 100 evaluations).** On the ellipsoid, a smooth bowl that a Gaussian process models well, the order after 100 evaluations is Bayesian optimization, the evolution strategy, then random search (medians 0.716, 8.05 and 85.6). On Rastrigin's function, whose local minima make the model's job harder, Bayesian optimization's lead over the evolution strategy has all but disappeared at 100 evaluations (medians 19.8 and 19.5, with nearly the same interquartile ranges), and random search is still last (38.9). The table gives the best value found, median [Q1, Q3]:

| Function | Method | After 25 | After 50 | After 100 | After 200 |
|---|---|---|---|---|---|
| Ellipsoid | Random search | 153 [118, 202] | 93.9 [79.5, 133] | 85.6 [54.1, 110] | 50.5 [31.5, 84.6] |
| Ellipsoid | (1+1)-ES | 123 [79.5, 295] | 39.7 [17.1, 69.7] | 8.05 [3.39, 18] | 1.29 [0.433, 2.76] |
| Ellipsoid | Bayesian optimization | 40.9 [28.6, 64.8] | 13 [6.43, 21.7] | 0.716 [0.461, 1.38] | 0.135 [0.0776, 0.164] |
| Rastrigin | Random search | 49.6 [42.2, 55.9] | 43.3 [37.7, 50.4] | 38.9 [33.4, 46.5] | 34.4 [29, 38.8] |
| Rastrigin | (1+1)-ES | 52.8 [42.6, 58.6] | 35.1 [31.5, 42.4] | 19.5 [14, 27.9] | 15.9 [9.97, 26] |
| Rastrigin | Bayesian optimization | 33.3 [23.2, 44.4] | 25.8 [20.2, 35.3] | 19.8 [14.4, 25.9] | 12.5 [8.74, 16.2] |

{{figure: budget-curves.svg | The same runs evaluation by evaluation: the best value found so far, median over 30 runs (lines) with the interquartile range (bands), on a log scale. Notice that on the ellipsoid Bayesian optimization (solid) pulls ahead within the first 25 evaluations, and from about 100 evaluations on its median is roughly ten times lower than the evolution strategy's (dashed). On Rastrigin's function, see how its lead shrinks after about 75 evaluations and the two bands overlap for most of the budget. Random search (dotted) stalls on both.}}

On the smooth ellipsoid, Bayesian optimization was ahead at every budget. Comparing every Bayesian run with every evolution strategy run, it found the better point in 80 to 96% of the 900 pairs, depending on the budget. On Rastrigin's function its lead was large at 25 evaluations (83% of pairs) and had nearly vanished by 100 (52%), recovering partly by 200 (64%). Neither method came close to the global minimum.

The price was computation. With 199 points observed, one Bayesian proposal took a median 0.092 s on the machine that ran the script, against about 5 microseconds for an evolution strategy step. Which cost matters depends on the evaluation:

- when an evaluation takes hours, 0.1 s per proposal is negligible and the sample efficiency is decisive;
- when an evaluation takes microseconds, the evolution strategy can make thousands of evaluations in the time Bayesian optimization makes one proposal.

The cubic cost of the Gaussian process in the number of points also makes Bayesian optimization expensive at large budgets in any case.

These are our observations on two toy functions in five dimensions, with a simple evolution strategy rather than [[cma-es|CMA-ES]]. They illustrate the trade-off rather than rank the methods. The [[no-free-lunch-theorems|no free lunch theorems]] say that no ranking holds across all problems. The practical choice depends on what an evaluation costs, how many variables there are, and whether the problem has the structure a model can learn.

## What we have learned

Evolved designs have been built and used: the ST5 antenna flew, and Keane's booms held up as scale models. In each case the engineers chose the representation and wrote the requirements into the fitness function, and evolution searched inside those choices. Evolution is the right tool when an evaluator is trusted, gradients are unhelpful, and evaluations can be spent by the thousand. When evaluations are scarce, our budget experiment put Bayesian optimization ahead on a smooth problem.

Thompson's circuit left a harder lesson. It used physics no one had asked it to use, and it failed where its fitness had never looked. Evolution finds solutions its designers did not intend often enough to fill a collection, and the next article, [[surprising-creativity-of-digital-evolution|the surprising creativity of digital evolution]], goes through its cases.

## References

- Hart, E., Ross, P., and Corne, D. (2005). Evolutionary scheduling: A review. *Genetic Programming and Evolvable Machines*, 6(2), 191–220.
- Hornby, G. S., Globus, A., Linden, D. S., and Lohn, J. D. (2006). Automated antenna design with evolutionary algorithms. In *Proceedings of AIAA Space 2006*, AIAA 2006-7242.
- Hornby, G. S., Lohn, J. D., and Linden, D. S. (2011). Computer-automated evolution of an X-band antenna for NASA's Space Technology 5 mission. *Evolutionary Computation*, 19(1), 1–23.
- Jameson, A. (1988). Aerodynamic design via control theory. *Journal of Scientific Computing*, 3(3), 233–260.
- Jin, Y. (2011). Surrogate-assisted evolutionary computation: Recent advances and future challenges. *Swarm and Evolutionary Computation*, 1(2), 61–70.
- Jones, D. R., Schonlau, M., and Welch, W. J. (1998). Efficient global optimization of expensive black-box functions. *Journal of Global Optimization*, 13(4), 455–492.
- Keane, A. J. (1995). Passive vibration control via unusual geometries: The application of genetic algorithm optimization to structural design. *Journal of Sound and Vibration*, 185(3), 441–453.
- Keane, A. J. (n.d.). Vibrations in space: Application to satellite truss design. Project page of the OPTIONS Design Exploration System, University of Southampton. https://www.soton.ac.uk/~ajk/truss/welcome.html
- Keane, A. J., and Bright, A. P. (1996). Passive vibration control via unusual geometries: Experiments on model aerospace structures. *Journal of Sound and Vibration*, 190(4), 713–719.
- Keane, A. J., and Brown, S. M. (1996). The design of a satellite boom with enhanced vibration performance using genetic algorithm techniques. In *Proceedings of Adaptive Computing in Engineering Design and Control '96 (ACEDC '96)*, Plymouth, UK, 107–113.
- Obayashi, S., Sasaki, D., Takeguchi, Y., and Hirose, N. (2000). Multiobjective evolutionary computation for supersonic wing-shape optimization. *IEEE Transactions on Evolutionary Computation*, 4(2), 182–187.
- Oyama, A., Liou, M.-S., and Obayashi, S. (2004). Transonic axial-flow blade optimization: Evolutionary algorithms/three-dimensional Navier-Stokes solver. *Journal of Propulsion and Power*, 20(4), 612–619.
- Paechter, B., Rankin, R. C., Cumming, A., and Fogarty, T. C. (1998). Timetabling the classes of an entire university with an evolutionary algorithm. In *Parallel Problem Solving from Nature (PPSN V)*, Lecture Notes in Computer Science 1498, 865–874. Springer.
- Thompson, A. (1997). An evolved circuit, intrinsic in silicon, entwined with physics. In *Evolvable Systems: From Biology to Hardware (ICES 1996)*, Lecture Notes in Computer Science 1259, 390–405. Springer.
- *Times Higher Education* (1998). Napier evolves ideal timetable. 13 February 1998.
- Turner, R., Eriksson, D., McCourt, M., Kiili, J., Laaksonen, E., Xu, Z., and Guyon, I. (2021). Bayesian optimization is superior to random search for machine learning hyperparameter tuning: Analysis of the black-box optimization challenge 2020. In *Proceedings of the NeurIPS 2020 Competition and Demonstration Track*, Proceedings of Machine Learning Research 133, 3–26.
