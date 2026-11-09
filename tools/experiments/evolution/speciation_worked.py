"""Worked example of species assignment, and per-generation trajectories, for the article
speciation-in-neat.

Uses neat.py (compatibility distance, Config) and speciation.py (TrackedPopulation).

Part 1. Assigning five new genomes to species, with c1 = c2 = 1.0, c3 = 0.4, delta_t = 3.0
and N = 1 (all genomes have fewer than 20 genes). Two species exist, in this order, with
representatives R1 (innovations 0, 1, 2) and R2 (innovations 0 to 4), genomes of the previous
generation; the new generation's members are G1 to G5 only. The genomes G1 to G5
are compared with the representatives in order and placed in the first species whose
representative is closer than delta_t; a genome close to neither founds a new species,
which becomes the next representative in the list. Prints every distance, every placement,
and the distances between members of the same species.

Part 2. Trajectories on XOR (seeds 0..29, paper settings except where named, capped at 150
generations; a run stops when solved, so later generations hold only the slower runs):
the number of species and the share of genomes with a hidden node at every generation, for
delta_t = 1, 2, 3, 4, 6, a dynamic threshold (target 10, step 0.3, start 3.0) and no
speciation. Prints the medians at generations 5, 10, 20 and 50. Used by
tools/figures/speciation-in-neat.py.

Part 3. A trace of one run (seed 0, paper settings) explaining sudden drops in the number of
species: for every generation, the species count, whether the population-stagnation rule
(footnote 2) fired in the reproduction before it, and the number of genes of the first
species' representative when the new generation was speciated. For the drops, the distance
from one genome of the new generation to that representative, as computed (N = 20 once the
representative has 20 genes) and with N = 1. Also the best fitness over generations 10..45.

Run: python tools/experiments/evolution/speciation_worked.py   (a few minutes)
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from neat import (Config, ConnGene, Genome, Population, compatibility_distance,  # noqa: E402
                  distance_terms, xor_evaluate)
from speciation import TrackedPopulation  # noqa: E402

CAP = 150


def genome(weights):
    """weights: {innovation: weight}. Node structure is irrelevant to the distance."""
    nodes = {0: "input", 1: "input", 2: "bias", 3: "output"}
    return Genome(nodes, {k: ConnGene(k, 0, 3, w) for k, w in weights.items()})


R1 = genome({0: 0.5, 1: -1.0, 2: 0.2})
R2 = genome({0: 1.5, 1: 0.0, 2: -0.8, 3: 1.0, 4: -0.5})
NEW = [
    ("G1", genome({0: 0.7, 1: -1.0, 2: 0.0, 3: 0.8})),
    ("G2", genome({0: 0.5, 1: -0.6, 2: 0.2, 5: 1.1, 6: -0.3})),
    ("G3", genome({0: 1.2, 1: 0.3, 2: -0.8, 3: 1.0, 4: -0.2, 7: 0.9})),
    ("G4", genome({0: 1.4, 1: -0.2, 2: -0.6, 3: 0.9})),
    ("G5", genome({0: -1.0, 1: 1.0, 6: 0.5, 7: 0.4, 8: -1.2, 9: 2.0})),
]


def part1():
    cfg = Config()
    print("Part 1. Species assignment, delta_t = 3.0, c1 = c2 = 1.0, c3 = 0.4, N = 1")
    species = [("S1", R1, []), ("S2", R2, [])]
    members = {"R1": R1, "R2": R2}
    for name, g in NEW:
        members[name] = g
        parts, placed = [], None
        for sname, rep, mem in species:
            e, d, w, m, _ = distance_terms(g, rep)
            delta = compatibility_distance(g, rep, cfg)
            parts.append(f"to {sname}: E={e} D={d} Wbar={w:.3f} delta={delta:.3f}")
            if delta < cfg.delta_t:
                placed = sname
                mem.append(name)
                break
        if placed is None:
            sname = f"S{len(species) + 1}"
            species.append((sname, g, [name]))
            placed = sname + " (new, representative)"
        print(f"  {name} innovations {sorted(g.conns)}: " + "; ".join(parts) + f"  -> {placed}")
    print("  members:", {s: m for s, _, m in species})
    print("  distances to the other representative, for genomes placed in the first that fit:")
    for name in ("G1", "G4"):
        print(f"    {name} to R2: {compatibility_distance(members[name], R2, cfg):.3f}")
    print("  distances within S1:")
    s1 = species[0][2]
    for i in range(len(s1)):
        for j in range(i + 1, len(s1)):
            a, b = members[s1[i]], members[s1[j]]
            e, d, w, m, _ = distance_terms(a, b)
            print(f"    {s1[i]}-{s1[j]}: E={e} D={d} Wbar={w:.3f} delta={compatibility_distance(a, b, cfg):.3f}")


CONDITIONS = [
    ("delta_t = 1.0", replace(Config(), delta_t=1.0), None),
    ("delta_t = 2.0", replace(Config(), delta_t=2.0), None),
    ("delta_t = 3.0", Config(), None),
    ("delta_t = 4.0", replace(Config(), delta_t=4.0), None),
    ("delta_t = 6.0", replace(Config(), delta_t=6.0), None),
    ("dynamic, target 10", Config(), 10),
    ("no speciation", replace(Config(), speciation=False), None),
]


def trajectory(args):
    cfg, target, seed = args
    pop = TrackedPopulation(replace(cfg), 2, 1, seed, target=target)
    r = pop.run(lambda g: xor_evaluate(g, cfg.sigmoid_slope), CAP)
    return {"species": [h.n_species for h in r.history], "hidden_share": pop.hidden_share,
            "sizes": [h.species_sizes for h in r.history], "solved": r.solved,
            "thresholds": pop.thresholds}


def trajectories(seeds=range(30)):
    jobs = [(cfg, target, s) for _, cfg, target in CONDITIONS for s in seeds]
    with ProcessPoolExecutor() as ex:
        res = list(ex.map(trajectory, jobs))
    n = len(seeds)
    return {name: res[k * n:(k + 1) * n] for k, (name, _, _) in enumerate(CONDITIONS)}


def median_at(rows, key, gen):
    live = [r[key][gen - 1] for r in rows if len(r[key]) >= gen]
    return (float(np.median(live)) if live else float("nan")), len(live)


def part2():
    print()
    print("Part 2. Medians over runs still going (count in parentheses)")
    data = trajectories()
    for name, rows in data.items():
        cells = []
        for g in (5, 10, 20, 50):
            sp, n = median_at(rows, "species", g)
            hs, _ = median_at(rows, "hidden_share", g)
            cells.append(f"g{g}: species {sp:g}, hidden share {hs:.2f} ({n})")
        print(f"  {name:20s} " + "; ".join(cells))
    return data


class TracePopulation(Population):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.trace = []
        self.fired = False

    def _reproduce(self):
        best = max(g.fitness for g in self.genomes)
        self.fired = best <= self.best_ever and self.pop_stagnant + 1 > self.cfg.population_stagnation
        super()._reproduce()

    def _allocate(self, eligible):
        if self.generation == 45:
            means = [sp.adjusted_sum for sp in eligible]
            print(f"  generation 45: {len(means)} species reproduce; mean fitness between 7 and 9 in "
                  f"{sum(7 <= m <= 9 for m in means)}; range {min(means):.2f}..{max(means):.2f}")
        return super()._allocate(eligible)

    def speciate(self):
        first = self.species[0].representative if self.species else None
        example = None
        if first is not None:
            g = self.genomes[5]
            e, d, w, m, n = distance_terms(g, first)
            example = (len(g.conns), n, compatibility_distance(g, first, self.cfg),
                       self.cfg.c1 * e + self.cfg.c2 * d + self.cfg.c3 * w)
        super().speciate()
        self.trace.append((self.generation, len(self.species), self.fired,
                           len(first.conns) if first is not None else None, example))
        self.fired = False


def part3():
    print()
    print("Part 3. Trace of seed 0, delta_t = 3.0")
    pop = TracePopulation(Config(), 2, 1, 0)
    r = pop.run(lambda g: xor_evaluate(g), 1000)
    prev = None
    for gen, n, fired, rep, ex in pop.trace:
        if prev is not None and prev >= 10 and n <= 3:
            print(f"  generation {gen}: species {prev} -> {n}; stagnation rule fired: {fired}; "
                  f"first representative has {rep} genes; genome 5 ({ex[0]} genes): "
                  f"delta = {ex[2]:.2f} as computed (N = {ex[1] if ex[1] >= 20 else 1}), "
                  f"{ex[3]:.2f} with N = 1")
        prev = n
    best = [h.best_fitness for h in r.history]
    print(f"  best fitness over generations 10..45: min {min(best[9:45]):.3f}, max {max(best[9:45]):.3f}; "
          f"generations 10..45 with best within 0.01 of 9: {sum(abs(b - 9) < 0.01 for b in best[9:45])} of 36")
    print(f"  species count over generations 18..45: min {min(t[1] for t in pop.trace[17:45])}, "
          f"max {max(t[1] for t in pop.trace[17:45])}")


if __name__ == "__main__":
    part1()
    part3()
    part2()
