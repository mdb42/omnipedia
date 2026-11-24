---
title: Coevolving Soft Robots with NEAT
summary: My CSC 742 final project, a from-scratch NEAT that evolved the bodies and neural controllers of 5×5 voxel robots on the EvoGym Walker task. The setup, the fitness after each stage of the implementation, what the speciation and scheduler runs showed, how far single runs can support the conclusions, and what a controlled follow-up would look like. Presented as a single-run case study.
tags: evolutionary computation, neuroevolution, NEAT, soft robotics, evolutionary robotics, project
topic: neuroevolution
---

This is my CSC 742 final project: a NEAT written from scratch that evolved the bodies (at most 5×5 voxels) and neural controllers of soft robots together on EvoGym's Walker-v0 task. Built and run one stage at a time, it produced robots that walk. The best fitness rose from 3.68 with random actuation to 5.61 after speciation, full sensation, connection toggling, four activation functions and a dynamic parameter scheduler were added. The clearest result is a lineage: with speciation, crawlers that first scored 1.17 survived in protected niches and their descendants reached 4.18, past the jumpers at 3.57 that the report says dominated without it. Each stage is a single run, so the results show that the implementation works but cannot rank its components.

The final project in CSC 742 was open-ended. I chose to implement [[neat-augmenting-topologies|NEAT]] from scratch and use it to evolve simulated soft robots, body and brain together, in the Evolution Gym (EvoGym) benchmark. Each robot was a body of at most 5×5 voxels with a neural network controlling its muscles. The task was EvoGym's simplest, Walker-v0: move right along flat ground as far as possible. Every earlier article in this unit evolved a network for a task with fixed inputs and outputs. Here the body evolved too. The system produced robots that walk, with a best fitness of 5.61. The article also weighs how much a sequence of single runs can say about which parts of the system mattered: it shows that the implementation works, and it cannot rank the components.

The code is public at github.com/mdb42/evogym-playground. The report and presentation describe the implementation stage by stage, with the best fitness each stage reached. The report poses three questions:

1. whether NEAT can coevolve neural controllers alongside bodies that keep changing;
2. how speciation protects new combinations of body and controller during evolution;
3. what implementation challenges arise in adapting NEAT to soft robots.

This article describes the project as submitted and reports its numbers as the report gives them. It then considers what kind of evidence those numbers are, one run per stage, and what a controlled experiment answering the project's questions would look like. The route runs in five steps:

1. the background, from Sims's virtual creatures to soft voxel robots, and why bodies and controllers are hard to evolve together;
2. the EvoGym benchmark and the Walker task;
3. the implementation, and how a body fixes its controller's inputs and outputs;
4. the stage-by-stage results, including the speciation and scheduler runs;
5. how far single runs support the conclusions, and a controlled follow-up.

{{video: 0xLV44NyVAY | My CSC 742 project presentation, "Coevolving Neural Networks and Body Morphologies for Soft Robotics using EvolutionGym".}}

## Evolving bodies and brains

Evolving a robot's body together with its controller goes back to Sims (1994), whose virtual creatures were built from blocks connected by joints. A directed-graph genotype described both the morphology and the neural circuitry that drove the joints. Selection for swimming, walking, jumping or following produced a variety of locomotion strategies.

Later work replaced rigid blocks with soft material. Cheney, MacCurdy, Clune and Lipson (2013) evolved robots made of soft voxels in four materials. Two were passive, and two expand and contract periodically in opposite phase. The body was encoded by a [[cppns-and-hyperneat|compositional pattern-producing network]] evolved with NEAT (CPPN-NEAT). Selected for speed, these robots moved faster than robots evolved with a direct voxel-by-voxel encoding, and their shapes looked more natural. Control in that study was fixed: the muscle voxels actuated on a set periodic cycle, and only the body evolved.

When the controller is evolved as well, a further difficulty appears. A controller is tuned to the body it grew up in, so most changes to the body make the robot worse until the controller readapts. Cheney, Bongard, SunSpiral and Lipson (2018) argued that this coupling is a main reason body-brain co-optimization stalls. They proposed **morphological innovation protection**: temporarily reducing selection pressure on individuals whose bodies have just changed, so that their controllers have time to catch up. The same idea, protecting a new structure until it is tuned, is what NEAT's [[speciation-in-neat|speciation]] does for new network structure (Stanley and Miikkulainen, 2002). [[evolutionary-robotics|Evolutionary robotics]] covers this line of work more widely.

## EvoGym and the Walker task

EvoGym (Bhatia et al., 2021) is a benchmark for co-designing soft robots. A robot is a grid of voxels, each one of five kinds: empty, rigid, soft, a horizontal actuator or a vertical actuator. The simulator models every voxel as a cross-braced square of springs in two dimensions. An actuator's action sets its target length, between 0.6 and 1.6 times its rest length.

The benchmark offers more than 30 locomotion and manipulation tasks. Its baselines pair a body optimizer with reinforcement learning (proximal policy optimization) that trains a controller for each proposed body. The body optimizer is a [[genetic-algorithms|genetic algorithm]], Bayesian optimization or CPPN-NEAT. The baselines use 5×5 bodies for most tasks, populations of 25 and at most 750 bodies per run, and average each result over 6 random seeds. The genetic algorithm did best overall, and all three failed on the hardest tasks.

In Walker-v0 the reward at each step is the distance the robot's center of mass moved to the right, in simulator units where a voxel is 0.1 wide. There is also a one-time bonus of 1 for reaching the end of the terrain. The fitness of a robot is the total reward over an episode, so a fitness of 5 corresponds to a net movement of about 50 voxel widths.

## The implementation

Each individual carried a body, a 5×5 integer grid, and a NEAT genome for its controller. Body and controller were evaluated together and inherited together, which the report calls single-population cooperative coevolution. There is no separate population of controllers to pair with bodies, as there would be in [[cooperative-coevolution|cooperative coevolution]] proper. The report describes the design as follows.

{{figure: genome-to-body.svg | One individual, with an illustrative body rather than one the project evolved. Each cell of the 5×5 grid holds a voxel type or is empty. Notice how the body fixes the controller's interface: this body has 19 non-empty voxels, so the network receives 2 × 19 = 38 sensor inputs plus a bias, and 9 muscle voxels, so it has 9 outputs. Everything between inputs and outputs is NEAT's to evolve.}}

The figure shows why body and controller cannot be evolved independently here. The size of the controller's input and output layers is a function of the body. So every body mutation that adds or removes a voxel also changes what the controller must read and drive.

**Example (a smaller body).** The controller of a body with 12 non-empty voxels, 4 of them muscles, has 2 × 12 = 24 sensor inputs plus the bias input, and 4 outputs, one per muscle voxel.

The design had five parts.

- **Bodies.** The initial bodies came from EvoGym's random sampler, which guarantees a connected body. A body mutation changed one or two voxels, the number drawn from a [[poisson-distribution|Poisson distribution]] whose rate is the morphology mutation rate. An empty position received a random voxel type. An occupied one was removed or changed to another type with equal probability. A flood fill rejected bodies that fell into pieces, with up to 10 attempts before the original body was kept. Body crossover was uniform, voxel by voxel, under the same connectivity check.
- **Controllers.** Each non-empty voxel supplied two sensor inputs, there was a bias input, and each muscle voxel had one output. Instead of starting from minimal networks, the implementation connected input-output pairs with probability 0.8. It also guaranteed every output at least one connection, so that no muscle started inactive. The mutations were weight perturbation or replacement, adding a connection (with a check against cycles), adding a node by splitting a connection, toggling a connection on or off, and changing a hidden node's activation among tanh, sigmoid, ReLU and identity.
- **Changing bodies.** When a body mutation added voxels, the genome gained input nodes, and each new muscle received an output node connected to the bias. When a body shrank, nothing was removed. The controller padded or truncated its input vector and ignored surplus outputs, so control patterns for lost parts stayed in the genome in case similar bodies returned.
- **NEAT machinery.** Genes carried innovation numbers, and crossover aligned them, taking unmatched genes from the fitter parent. Species were formed with the compatibility distance using $c_1 = c_2 = 1.0$ and $c_3 = 0.4$, and an initial threshold of 3.0. Those are the values Stanley and Miikkulainen (2002) used in all their experiments except the hardest pole-balancing variant, with a population of 150. Here the threshold was adjusted every generation to steer toward six species, and species younger than five generations were protected from removal. Parents were chosen by tournaments of five among the top 30% of a species, with three global elites.
- **Scale.** The report gives a population of 500, 400 generations, and evaluation spread across CPU cores, which brought a run from days to hours.

{{figure: body-mutation.svg | Two body mutations of the illustrative body. Compare the two outcomes. Filling the empty center with a vertical muscle keeps the body in one piece, so it is accepted: the genome gains two sensor inputs for the new voxel and one output for the new muscle, connected to the bias. Removing the vertical muscle above the left foot leaves that foot attached to nothing, the flood fill finds two pieces, and the mutation is retried, up to 10 times before the original body is kept.}}

The connectivity check is a flood fill. Start at any voxel, and repeatedly visit non-empty neighbors that share an edge. Then compare the number visited with the number of non-empty voxels. If they differ, the body has fallen into pieces.

{{figure: pipeline.svg | One generation of the project's loop, as the report describes its parts. Notice that every stage acts on the pair: the robot is evaluated as a whole, species are formed with the compatibility distance, and crossover and mutation produce a new body and a new genome together.}}

With the design in place, the next question is how each part showed up in the results.

## Stage by stage

The project was built incrementally, and each stage was run and recorded. Here is the report's table, with the stage descriptions from the report and presentation:

| Stage | What changed | Best fitness |
|---|---|---|
| Random control | Bodies evolve; every muscle receives a random action at every step | 3.68 |
| Neural network, mutation only | NEAT-style networks with 8 sensor inputs, tanh units, no crossover | 3.05 |
| With crossover | Crossover of networks by position in the gene list, uniform crossover of bodies | 3.26 |
| Protected niche evolution | Speciation by compatibility distance | 4.18 |
| Full sensation | Two inputs per voxel instead of 8 in total | 4.39 |
| Enable/disable, activation functions | Toggling connections; four activation functions | 5.14 |
| Dynamic parameter scheduling | The scheduler described below | 5.61 |

Each stage came with a recorded video, and the report describes what changed in behavior.

- **Random control.** Evolution found bodies with vertical muscles aligned in columns, which hop.
- **Neural control.** Adding neural control lowered the best fitness while producing gaits that looked more coordinated. The report attributes the drop to the larger search space, since evolution now had to find a controller as well as a body.
- **First crossover.** It aligned genes by position rather than by innovation number, and produced robots with "functionless body mass grafted onto functional lower bodies".

The speciation stage gives the project's clearest observation. The report says that in early experiments, jumpers with synchronized vertical muscles, at fitness 3.57, would dominate without speciation. With speciation enabled, robots with a shuffling, crawling gait, which at first scored only 1.17, survived in protected niches instead of being displaced. Their descendants reached 4.18, the best result up to that point. That is the behavior speciation is designed to produce, and the report describes it happening.

With full sensation, the best robot moved with a rippling wave through its body. With connection toggling and the extra activation functions, the report describes the first bipedal gait. The report also mentions a preliminary experiment that began from much sparser networks. After 100 generations its robots had learned to roll after falling rather than walk. The report treats this as a deceptive local optimum and as support for the denser starting networks. Deception of this kind is what novelty search was designed to escape: on Lehman and Stanley's deceptive maze, described in [[map-elites-and-novelty-search|MAP-Elites and novelty search]], it solved 39 of 40 runs against 3 for fitness-based NEAT.

The last row of the table, 5.61, came from the stage with the most moving parts.

## The scheduler run

The final stage added a scheduler that adjusted the parameters at every generation. As the report describes it, the scheduler had these mechanisms:

- three fixed phases with progressively lower mutation rates: exploration until generation 50, optimization until 150, and fine-tuning after that;
- after 15 generations without a new best, it multiplied the mutation rates by 1.5;
- after 30, it raised them further and halved the compatibility threshold;
- it adjusted the threshold toward the target of six species;
- it made the weight-mutation strength oscillate sinusoidally with a 25-generation period;
- it injected random individuals when the population seemed to have converged.

The fitness plot of that run shows the best fitness rising from about 0.7 to about 4.5 within roughly the first 30 generations. It then stays between about 4.6 and 4.8 until shortly before generation 300. It climbs in steps to 5.61 by about generation 350, and stays there until the run ends at 400. The average fitness falls toward zero during the plateau. The species count swings between 1 and 29 and never settles at the target of six.

The report traces the plateau to how stagnation was detected. Any improvement, however small, reset the 15-generation counter, and the fixed phases kept mutation rates low regardless of progress. It reads the oscillation in species count as a control problem, with an adjustment too gentle to stop fragmentation and an emergency halving that overshot. Its proposed remedies are:

- a minimum size for what counts as improvement;
- shorter stagnation windows;
- adjustment rates that scale with the distance from the target species count;
- decoupling the fixed phases from the performance-based interventions.

The stage table and the scheduler run are the project's evidence. The next section sets out what they show.

## Reading the results

**Example (crossover's 0.21).** Adding crossover moved the best fitness from 3.05 to 3.26. That does not show, on its own, that crossover helped. Each stage is a single run, so a difference of 0.21 could come from crossover, from other changes in the code, or from the seed, as the first point below explains.

**Each row of the stage table is one run.** The stages differ in code, possibly in settings, and in random seed, and no stage was repeated. The run-to-run spread of best fitness under a fixed configuration is unknown. So differences of 0.2, such as 3.05 to 3.26 or 4.18 to 4.39, cannot be attributed to the component that was added. Some may be. The stage table records the history of a growing implementation. It is good evidence that the implementation worked, since the robots walk. It is not an ablation study. The report's conclusion that every component "proved essential" would need the components removed one at a time from the final system, with repeated runs, to support it.

**The 52% improvement is measured against a morphology-only baseline.** $(5.61 - 3.68)/3.68 = 0.524$, so the arithmetic is right. But 3.68 is the best body evolved for random actuation. It is not a neural controller with its training removed, and not the same system with one part disabled. It shows that the final system beat body evolution alone, in one run each.

**The scheduler's effect is not isolated.** The late climb came in a run whose scheduler changed many things at once, and the run is also the one the scheduler's design was judged on. Whether the climb is due to the scheduler, to one of its mechanisms, or to chance would take repeated runs with and without it.

**The speciation observation is the strongest.** It rests on a lineage followed under speciation, crawlers at 1.17 whose descendants reached 4.18, rather than only on a difference of best fitness between runs, so it depends less on the run-to-run spread. It shows that protection let a low-fitness lineage survive and later pass the jumpers' 3.57, which is the qualitative point the report makes.

## A controlled follow-up

The project's three research questions can be answered with the same code, and the design follows from the points above.

1. **Fix and record the protocol.** Save the full configuration of every run with its seed and results. Hold the evaluation settings and the budget of evaluations constant across conditions, so that any difference between conditions comes from the component being tested.
2. **Repeat every condition.** One run per configuration cannot separate a design choice from luck. EvoGym's own baselines averaged 6 seeds per algorithm. Ten to thirty runs per condition, reported as median and interquartile range with an [[effect-sizes|effect size]], as in the [[de-jong-test-functions-ga|De Jong rerun]], would show how large the run-to-run spread is before any component is credited.
3. **Ablate from a common base.** Remove one component at a time from the final system (speciation, crossover, full sensation, activation diversity, the scheduler) under an equal budget of evaluations. That replaces adding them in sequence with other changes in between.
4. **Use baselines that isolate body and brain.** Body evolution with random actuation; a fixed hand-designed walker with an evolved controller; evolved bodies with an open-loop periodic actuation like that of Cheney et al. (2013). These say how much each half contributes.
5. **Test protection directly.** Bodies changed by mutation throughout the run, which is the situation Cheney et al. (2018) studied. Comparing speciation with their morphological innovation protection, or with both, would test the project's second question head-on.

## What I take from it

The project met its main aim: a working NEAT, written from scratch, evolved bodies and controllers together and produced robots that walk. Its clearest finding is the protected crawler lineage. Its most useful lesson is about evidence. A sequence of single runs, each with new code, can show that an implementation works and suggest where to look, but it cannot rank the components. The same is true of a scheduler with many interacting mechanisms tuned on the run it is judged by. The code is public, which makes a controlled follow-up straightforward to set up.

Against the report's three questions, the answers on this page are these:

1. NEAT did coevolve controllers with changing bodies. The evidence is the robots themselves and the stage table, one run per stage.
2. Speciation protected a new combination by giving it a niche of its own. Without speciation, the report says, jumpers at fitness 3.57 would dominate. With it, crawlers at 1.17 survived in protected niches, and their descendants reached 4.18. New species were also protected from removal for their first five generations.
3. The main challenges were these: the controller's inputs and outputs change with the body (the design section); sparse starting networks led to rolling instead of walking; the stagnation counter, reset by any small improvement, let the scheduler run stay on a plateau that the report puts at 250 generations; and the species count was hard to steer to its target.

## What comes next

The report gives a population of 500 and 400 generations, and spreading evaluation across CPU cores brought a run from days to hours. Evaluating fitness is usually the expensive part of an evolutionary algorithm. The next topic, [[parallel-and-coevolutionary-algorithms|parallel and coevolutionary algorithms]], covers how that work is divided among processors, and what changes when the population is split into subpopulations or when fitness depends on other evolving individuals, as in [[cooperative-coevolution|cooperative coevolution]]. It begins with [[master-slave-parallel-evaluation|master-slave parallel evaluation]].

## References

- Bhatia, J., Jackson, H., Tian, Y., Xu, J., and Matusik, W. (2021). Evolution Gym: A large-scale benchmark for evolving soft robots. In *Advances in Neural Information Processing Systems 34*, 2201–2214.
- Cheney, N., Bongard, J., SunSpiral, V., and Lipson, H. (2018). Scalable co-optimization of morphology and control in embodied machines. *Journal of the Royal Society Interface*, 15(143), 20170937.
- Cheney, N., MacCurdy, R., Clune, J., and Lipson, H. (2013). Unshackling evolution: Evolving soft robots with multiple materials and a powerful generative encoding. In *Proceedings of the 15th Annual Conference on Genetic and Evolutionary Computation (GECCO '13)*, 167–174.
- Sims, K. (1994). Evolving virtual creatures. In *Proceedings of the 21st Annual Conference on Computer Graphics and Interactive Techniques (SIGGRAPH '94)*, 15–22.
- Stanley, K. O., and Miikkulainen, R. (2002). Evolving neural networks through augmenting topologies. *Evolutionary Computation*, 10(2), 99–127.
