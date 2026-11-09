"""Worked examples and growth statistics for the article neat-augmenting-topologies.

Uses the NEAT implementation in neat.py (same directory) with its default (paper) settings.

Part 1. What the add-node mutation does to a network's function. A minimal XOR genome
(inputs 0 and 1, bias 2, output 3) with weights 2, 2 and -1 computes OR. Its connection
0 -> 3 is split by neat.mutate_add_node: the old gene is disabled, a hidden node is added,
the gene into it gets weight 1 and the gene out of it the old weight 2. Prints the outputs
and fitness before and after on the four XOR patterns, and the same for the alternative of
a new connection with weight 0 (which would not change the function at all).

Part 2. Growth over a run: for seeds 0..29 with the paper's settings (cap 1000 generations),
the population's mean number of hidden nodes and of enabled connections per genome at each
generation, and the hidden nodes of the generation's best genome. Reported as the median
over the runs still going at generations 1, 10, 25, 50, 100 and 200.

Part 3. Two solutions drawn in the article: the winners of seed 1 (one hidden node) and of
seed 2. Prints every enabled connection with its weight and the network's outputs.

Run: python tools/experiments/evolution/neat_worked.py   (about a minute)
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from neat import (Config, ConnGene, Genome, InnovationTracker, Population,  # noqa: E402
                  mutate_add_node, run_xor, xor_evaluate, XOR_X)

CHECK = (1, 10, 25, 50, 100, 200)


def minimal_or():
    nodes = {0: "input", 1: "input", 2: "bias", 3: "output"}
    conns = {0: ConnGene(0, 0, 3, 2.0), 1: ConnGene(1, 1, 3, 2.0), 2: ConnGene(2, 2, 3, -1.0)}
    return Genome(nodes, conns)


def part1():
    print("Part 1. Add-node on a minimal OR network")
    g = minimal_or()
    before = g.activate(XOR_X)[:, 0]
    fb = xor_evaluate(g)[0]
    h = g.copy()

    class SplitFirst:            # a stand-in rng that always picks the first enabled gene
        def integers(self, n):
            return 0

    mutate_add_node(h, SplitFirst(), InnovationTracker(3, 4))
    h._net = None
    after = h.activate(XOR_X)[:, 0]
    fa = xor_evaluate(h)[0]
    for k, c in sorted(h.conns.items()):
        print(f"    gene {k}: {c.src}->{c.dst} weight {c.weight} {'enabled' if c.enabled else 'disabled'}")
    print("    pattern   before    after   hidden node value")
    hid = 1 / (1 + np.exp(-4.9 * XOR_X[:, 0]))
    for x, b, a, hv in zip(XOR_X, before, after, hid):
        print(f"    {x.astype(int).tolist()}   {b:.4f}   {a:.4f}   {hv:.4f}")
    print(f"    fitness before {fb:.4f}, after {fa:.4f}")


class GrowthPopulation(Population):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.mean_hidden, self.mean_enabled = [], []

    def _record(self, n_evaluated):
        super()._record(n_evaluated)
        done = self.genomes[:n_evaluated]
        self.mean_hidden.append(float(np.mean([g.hidden_count() for g in done])))
        self.mean_enabled.append(float(np.mean([g.enabled_count() for g in done])))


def growth_run(seed):
    pop = GrowthPopulation(Config(), 2, 1, seed)
    r = pop.run(lambda g: xor_evaluate(g), 1000)
    return {"seed": seed, "solved": r.solved, "generations": r.generations,
            "mean_hidden": pop.mean_hidden, "mean_enabled": pop.mean_enabled,
            "best_hidden": [h.best_hidden for h in pop.history],
            "n_species": [h.n_species for h in pop.history]}


def growth_runs(seeds=range(30)):
    with ProcessPoolExecutor() as ex:
        return list(ex.map(growth_run, seeds))


def at(runs, key, gen):
    vals = [r[key][gen - 1] for r in runs if len(r[key]) >= gen]
    return (float(np.median(vals)) if vals else float("nan")), len(vals)


def part2():
    print()
    print("Part 2. Growth over generations, seeds 0..29 (median over runs still going)")
    runs = growth_runs()
    for gen in CHECK:
        mh, n = at(runs, "mean_hidden", gen)
        me, _ = at(runs, "mean_enabled", gen)
        bh, _ = at(runs, "best_hidden", gen)
        print(f"    generation {gen:4d} ({n:2d} runs): mean hidden {mh:.2f}, "
              f"mean enabled connections {me:.2f}, best genome's hidden {bh:.1f}")
    return runs


def part3():
    print()
    print("Part 3. Winners of seeds 1 and 2")
    for seed in (1, 2):
        r = run_xor(seed)
        w = r.winner
        print(f"  seed {seed}: generation {r.generations}, evaluations {r.evaluations}, "
              f"hidden {w.hidden_count()}, enabled {w.enabled_count()}, genes {len(w.conns)}")
        for k, c in sorted(w.conns.items()):
            print(f"    gene {k:3d}: {c.src:2d} -> {c.dst:2d}  weight {c.weight:7.3f}"
                  f"{'' if c.enabled else '  (disabled)'}")
        print("    outputs:", np.round(w.activate(XOR_X)[:, 0], 4).tolist())


if __name__ == "__main__":
    part1()
    part2()
    part3()
