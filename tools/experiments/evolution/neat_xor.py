"""NEAT on XOR: the crossover example of Stanley and Miikkulainen (2002, Figure 4), the XOR
experiment repeated over 100 seeds, and XOR versions of the paper's ablations.

Article: neat-augmenting-topologies. Uses neat.py (same directory); see its docstring for every
parameter and for the choices the paper leaves open.

Part 1. The two parents of the paper's Figure 4 (3 inputs, node 4 the output, hidden nodes 5
and 6), built by hand with all weights 0.5, so W_bar = 0. Prints the matching, disjoint and
excess genes, the compatibility distance, and the child of an equal-fitness crossover for
numpy seed 0.

Part 2. XOR with the paper's settings: population 150, seeds 0..99, at most 1000 generations.
For each run: evaluations up to and including the first genome that solves XOR, generations,
hidden nodes and enabled connections of that genome. Reported as median [Q1, Q3] and mean
(standard deviation), with the number of failures and of one-hidden-node solutions.

Part 3. Ablations on XOR, seeds 0..29, at most 1000 generations, each changing one thing:
    no growth:     every genome starts as a fully connected 2-2-1 network (inputs and bias to
                   both hidden units, hidden units and bias to the output) and the add-node and
                   add-connection probabilities are 0;
    random start:  initial genomes with 1..10 hidden nodes and random feed-forward links (each
                   possible link with probability 0.5);
    nonspeciated:  random start as above, and every genome in one species (as in the paper,
                   whose nonspeciated ablation also started from random topologies);
    nonmating:     no crossover (all offspring by mutation only);
    full NEAT:     the settings of Part 2, seeds 0..29.
The paper ran its ablations on double pole balancing with velocities, not on XOR.

Part 2 also reports, for the runs slower and faster than the median, the median number of
generations in which the best fitness lay within 0.01 of 9 (three patterns right, one wrong).

Part 4. Sensitivity to the choices the paper leaves open, seeds 0..29, at most 300 generations,
one change at a time: the default; initial weights in [-1, 1]; perturbation [-1, 1];
Gaussian perturbation (sd 0.5); weights clamped to [-3, 3], [-4, 4] and [-8, 8]; top 50% of
each species as parents; exclusive mutations. Also the default without the population-
stagnation rule of footnote 2, at most 1000 generations.

Run: python tools/experiments/evolution/neat_xor.py   (several minutes)
"""
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from neat import (Config, ConnGene, Genome, compatibility_distance,  # noqa: E402
                  crossover, distance_terms, run_xor)


def figure4_parents():
    nodes = {1: "input", 2: "input", 3: "input", 4: "output", 5: "hidden"}

    def g(innov, s, d, enabled=True):
        return ConnGene(innov, s, d, 0.5, enabled)

    p1 = Genome(dict(nodes), {k.innov: k for k in [
        g(1, 1, 4), g(2, 2, 4, False), g(3, 3, 4), g(4, 2, 5), g(5, 5, 4), g(8, 1, 5)]})
    p2 = Genome({**nodes, 6: "hidden"}, {k.innov: k for k in [
        g(1, 1, 4), g(2, 2, 4, False), g(3, 3, 4), g(4, 2, 5), g(5, 5, 4, False),
        g(6, 5, 6), g(7, 6, 4), g(9, 3, 5), g(10, 1, 6)]})
    return p1, p2


def describe(genome):
    return " ".join(f"{k}:{c.src}->{c.dst}{'' if c.enabled else '(off)'}"
                    for k, c in sorted(genome.conns.items()))


def part1():
    print("Part 1. Figure 4 parents")
    p1, p2 = figure4_parents()
    print("  parent 1:", describe(p1))
    print("  parent 2:", describe(p2))
    e, d, wbar, m, n = distance_terms(p1, p2)
    print(f"  matching {m}, disjoint {d}, excess {e}, W_bar {wbar}, larger genome {n} genes")
    print(f"  delta (N = 1 below 20 genes) = {compatibility_distance(p1, p2, Config()):.2f}")
    child = crossover(p1, p2, np.random.default_rng(0), Config())
    print("  child, equal fitness, seed 0:", describe(child))
    p1.fitness = 2.0
    child = crossover(p1, p2, np.random.default_rng(0), Config())
    print("  child, parent 1 fitter, seed 0:", describe(child))


def summarize(runs):
    ok = [r for r in runs if r.solved]
    ev = np.array([r.evaluations for r in ok])
    gen = np.array([r.generations for r in ok])
    hid = np.array([r.winner.hidden_count() for r in ok])
    con = np.array([r.winner.enabled_count() for r in ok])

    def mq(a):
        q1, med, q3 = np.percentile(a, [25, 50, 75])
        return f"{med:,.1f} [{q1:,.1f}, {q3:,.1f}]; mean {a.mean():,.2f} (sd {a.std(ddof=1):,.2f})"

    out = {
        "failures": len(runs) - len(ok),
        "evaluations": mq(ev),
        "generations": mq(gen),
        "hidden nodes": mq(hid),
        "enabled connections": mq(con),
        "worst evaluations": f"{ev.max():,}",
        "one-hidden-node solutions": int(np.sum(hid == 1)),
    }
    for k, v in out.items():
        print(f"    {k}: {v}")


def plateau_generations(run):
    return sum(1 for h in run.history if abs(h.best_fitness - 9.0) < 0.01)


def part2():
    print()
    print("Part 2. XOR, paper settings, seeds 0..99, cap 1000 generations")
    runs = [run_xor(s, Config(), 1000) for s in range(100)]
    summarize(runs)
    ok = [r for r in runs if r.solved]
    med = np.median([r.evaluations for r in ok])
    slow = [plateau_generations(r) for r in runs if not r.solved or r.evaluations > med]
    fast = [plateau_generations(r) for r in ok if r.evaluations <= med]
    print(f"    generations with best fitness within 0.01 of 9, median: "
          f"slower half (incl. failures) {np.median(slow):.1f}, faster half {np.median(fast):.1f}")
    print("  first 30 seeds only:")
    summarize(runs[:30])
    return runs


def part3(full_runs):
    print()
    print("Part 3. Ablations on XOR, seeds 0..29, cap 1000 generations")
    base = Config()
    variants = [
        ("no growth (fixed 2-2-1)", replace(base, initial="hidden_layer", initial_hidden=2,
                                            p_add_node=0.0, p_add_conn=0.0)),
        ("random start", replace(base, initial="random", initial_hidden=10)),
        ("nonspeciated (random start)", replace(base, initial="random", initial_hidden=10,
                                                speciation=False)),
        ("nonmating", replace(base, mutate_only_prob=1.0)),
    ]
    for name, cfg in variants:
        print(f"  {name}:")
        summarize([run_xor(s, cfg, 1000) for s in range(30)])
    print("  full NEAT (Part 2, seeds 0..29):")
    summarize(full_runs[:30])


def part4():
    print()
    print("Part 4. Sensitivity, seeds 0..29, cap 300 generations (last row: cap 1000)")
    base = Config()
    variants = [
        ("default", base, 300),
        ("initial weights [-1, 1]", replace(base, weight_init=1.0), 300),
        ("perturbation [-1, 1]", replace(base, weight_perturb=1.0), 300),
        ("Gaussian perturbation, sd 0.5", replace(base, perturb_dist="gaussian"), 300),
        ("weights clamped to [-3, 3]", replace(base, weight_max=3.0), 300),
        ("weights clamped to [-4, 4]", replace(base, weight_max=4.0), 300),
        ("weights clamped to [-8, 8]", replace(base, weight_max=8.0), 300),
        ("top 50% reproduce", replace(base, survival_fraction=0.5), 300),
        ("exclusive mutations", replace(base, exclusive_mutations=True), 300),
        ("no population-stagnation rule", replace(base, population_stagnation=10**9), 1000),
    ]
    for name, cfg, cap in variants:
        runs = [run_xor(s, cfg, cap) for s in range(30)]
        ok = [r for r in runs if r.solved]
        q1, med, q3 = np.percentile([r.evaluations for r in ok], [25, 50, 75])
        hid = np.median([r.winner.hidden_count() for r in ok])
        print(f"  {name:32s} failures {len(runs) - len(ok):2d}; evaluations "
              f"{med:,.0f} [{q1:,.0f}, {q3:,.0f}]; hidden nodes {hid:.1f}")


if __name__ == "__main__":
    part1()
    part3(part2())
    part4()
