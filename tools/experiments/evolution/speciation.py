"""Speciation in NEAT on XOR: on versus off, fixed thresholds, and a dynamic threshold.

Article: speciation-in-neat.

Uses the NEAT implementation in neat.py (same directory), whose defaults follow Stanley and
Miikkulainen (2002, section 4.1): population 150, c1 = c2 = 1.0, c3 = 0.4, delta_t = 3.0,
15-generation species stagnation, species champions copied when a species has more than
five members, explicit fitness sharing with offspring in proportion to each species' summed
adjusted fitness. See neat.py for the choices the paper leaves open.

Part 1 prints two worked examples: the compatibility distance between two small genomes
built by hand, and the offspring allocation that explicit fitness sharing gives a toy
population.

Part 2 runs XOR (the paper's fitness, (4 - sum |error|)^2; solved when every output is on
the correct side of 0.5) for 30 seeds (seed = 0..29) per condition, up to 1,000 generations:
  delta_t = 3.0       the paper's setting (speciation on)
  delta_t = 1.0, 2.0, 4.0, 6.0   other fixed thresholds
  dynamic, target 10  delta_t starts at 3.0; after each generation's speciation it rises by
                      0.3 if there are more than 10 species and falls by 0.3 (not below 0.3)
                      if there are fewer (the scheme of Stanley and Miikkulainen, 2004)
  no speciation       every genome in one species, so no fitness sharing (neat.py's
                      speciation = False); minimal initial networks as in full NEAT
  no speciation, random start   as above but each initial genome has 1..10 hidden nodes
                      with random links (neat.py initial = "random"), the design of the
                      paper's nonspeciated ablation (section 5.5)
For each condition: runs solved, evaluations to solve (median [Q1, Q3] over solved runs),
generations to solve, hidden nodes in the winner, and the number of species and the share
of genomes with at least one hidden node at generations 1, 5, 10, 20, 50 and 100 (median
over the runs still going at that generation, with that count in parentheses).

Run:  python tools/experiments/evolution/speciation.py
"""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np

from neat import (Config, ConnGene, Genome, Population, compatibility_distance,
                  distance_terms, xor_evaluate)

SEEDS = range(30)
MAX_GEN = 1000
CHECK_GENS = (1, 5, 10, 20, 50, 100)


class TrackedPopulation(Population):
    """Population that also records the share of genomes with a hidden node, and can
    adjust delta_t toward a target species count after each speciation."""

    def __init__(self, cfg, n_inputs, n_outputs, seed, target=None, step=0.3, floor=0.3):
        super().__init__(cfg, n_inputs, n_outputs, seed)
        self.target, self.step, self.floor = target, step, floor
        self.hidden_share = []
        self.thresholds = []

    def speciate(self):
        super().speciate()
        if self.target is not None:
            n = len(self.species)
            if n > self.target:
                self.cfg = replace(self.cfg, delta_t=self.cfg.delta_t + self.step)
            elif n < self.target:
                self.cfg = replace(self.cfg, delta_t=max(self.floor, self.cfg.delta_t - self.step))
        self.thresholds.append(self.cfg.delta_t)

    def _record(self, n_evaluated):
        super()._record(n_evaluated)
        done = self.genomes[:n_evaluated]
        self.hidden_share.append(float(np.mean([g.hidden_count() > 0 for g in done])))


def q(values):
    if not values:
        return "-"
    a = np.asarray(values, dtype=float)
    return "%g [%g, %g]" % (np.median(a), np.percentile(a, 25), np.percentile(a, 75))


def run_one(args):
    """One seeded run; returns plain values so that runs can go to worker processes."""
    cfg, target, seed = args
    pop = TrackedPopulation(replace(cfg), 2, 1, seed, target=target)
    r = pop.run(lambda g: xor_evaluate(g, cfg.sigmoid_slope), MAX_GEN)
    return {"solved": r.solved, "evaluations": r.evaluations, "generations": r.generations,
            "hidden": r.winner.hidden_count() if r.winner else None,
            "species": [h.n_species for h in r.history],
            "hidden_share": pop.hidden_share, "thresholds": pop.thresholds}


def summarize(name, rows):
    solved = [r for r in rows if r["solved"]]
    print("\n== %s" % name)
    print("solved %d/30;  evaluations %s;  generations %s;  winner hidden nodes %s" % (
        len(solved), q([r["evaluations"] for r in solved]), q([r["generations"] for r in solved]),
        q([r["hidden"] for r in solved])))
    unsolved = [r for r in rows if not r["solved"]]
    if unsolved:
        print("unsolved runs: evaluations %d each" % unsolved[0]["evaluations"])
    parts_s, parts_h, parts_t = [], [], []
    for g in CHECK_GENS:
        live = [r for r in rows if len(r["species"]) >= g]
        if not live:
            parts_s.append("g%d: -" % g)
            parts_h.append("g%d: -" % g)
            parts_t.append("g%d: -" % g)
            continue
        parts_s.append("g%d: %g (%d)" % (g, np.median([r["species"][g - 1] for r in live]), len(live)))
        parts_h.append("g%d: %.2f" % (g, np.median([r["hidden_share"][g - 1] for r in live])))
        parts_t.append("g%d: %.1f" % (g, np.median([r["thresholds"][g - 1] for r in live])))
    print("species (median, runs live):  " + "  ".join(parts_s))
    print("share with a hidden node:     " + "  ".join(parts_h))
    if name.startswith("dynamic"):
        print("delta_t after speciation:     " + "  ".join(parts_t))
    print("maximum species in a run: %s" % q([max(r["species"]) for r in rows]))


def worked_examples():
    print("Part 1a. Compatibility distance between two hand-built genomes")
    nodes = {0: "input", 1: "input", 2: "bias", 3: "output", 4: "hidden", 5: "hidden"}
    a = Genome(dict(nodes), {
        0: ConnGene(0, 0, 3, 0.5), 1: ConnGene(1, 1, 3, -1.0), 2: ConnGene(2, 2, 3, 0.2),
        3: ConnGene(3, 0, 4, 1.0), 4: ConnGene(4, 4, 3, 0.8)})
    a.conns[0].enabled = False
    b = Genome(dict(nodes), {
        0: ConnGene(0, 0, 3, 0.9), 1: ConnGene(1, 1, 3, -0.4), 2: ConnGene(2, 2, 3, 0.2),
        5: ConnGene(5, 1, 5, 1.0), 6: ConnGene(6, 5, 3, -1.5), 7: ConnGene(7, 2, 5, 0.3)})
    print("genome A innovations:", sorted(a.conns), " genome B innovations:", sorted(b.conns))
    e, d, w, m, n = distance_terms(a, b)
    print("excess E = %d, disjoint D = %d, matching = %d, mean |weight difference| W = %.4f, "
          "larger genome N = %d" % (e, d, m, w, n))
    for c3, dt in ((0.4, 3.0), (3.0, 4.0)):
        cfg = replace(Config(), c3=c3, delta_t=dt)
        delta = compatibility_distance(a, b, cfg)
        print("c1 = c2 = 1.0, c3 = %.1f (N = 1 since both have fewer than 20 genes): delta = %.4f, "
              "same species at delta_t = %.1f: %s" % (c3, delta, dt, delta < dt))
    big = Config()
    delta_n = big.c1 * e / n + big.c2 * d / n + big.c3 * w
    print("for comparison, dividing by N = %d instead: delta = %.4f" % (n, delta_n))
    # genome C: A with every weight raised by 1.0 and one new connection (innovation 5)
    c = a.copy()
    for g in c.conns.values():
        g.weight += 1.0
    c.conns[5] = ConnGene(5, 1, 4, 0.7)
    e, d, w, m, n = distance_terms(a, c)
    print("genome C = A with every weight + 1.0 and one new gene (innovation 5): "
          "E = %d, D = %d, W = %.4f" % (e, d, w))
    for c3, dt in ((0.4, 3.0), (3.0, 4.0)):
        cfg = replace(Config(), c3=c3, delta_t=dt)
        delta = compatibility_distance(a, c, cfg)
        print("  c3 = %.1f: delta(A, C) = %.4f, same species at delta_t = %.1f: %s"
              % (c3, delta, dt, delta < dt))

    print("\nPart 1b. Explicit fitness sharing and offspring allocation, population of 10")
    species = {"S1 (6 members)": [9, 9, 9, 8, 8, 8], "S2 (3 members)": [12, 10, 8],
               "S3 (1 member)": [6]}
    total_raw = sum(sum(v) for v in species.values())
    adj = {k: sum(f / len(v) for f in v) for k, v in species.items()}
    total_adj = sum(adj.values())
    for k, v in species.items():
        print("%-16s raw sum %4.1f  share of raw %.3f  adjusted sum (= mean) %.3f  "
              "share of adjusted %.3f  offspring of 10: %.2f" % (
                  k, sum(v), sum(v) / total_raw, adj[k], adj[k] / total_adj,
                  10 * adj[k] / total_adj))


def main():
    worked_examples()
    print("\nPart 2. XOR, 30 seeds per condition, up to %d generations" % MAX_GEN)
    base = Config()
    conditions = [
        ("delta_t = 3.0 (paper)", base, None),
        ("delta_t = 1.0", replace(base, delta_t=1.0), None),
        ("delta_t = 2.0", replace(base, delta_t=2.0), None),
        ("delta_t = 4.0", replace(base, delta_t=4.0), None),
        ("delta_t = 6.0", replace(base, delta_t=6.0), None),
        ("dynamic, target 10 species", base, 10),
        ("no speciation", replace(base, speciation=False), None),
        ("no speciation, random start", replace(base, speciation=False, initial="random"), None),
    ]
    jobs = [(cfg, target, seed) for _, cfg, target in conditions for seed in SEEDS]
    with ProcessPoolExecutor() as ex:   # runs are independent and seeded, so order is irrelevant
        results = list(ex.map(run_one, jobs))
    for k, (name, _, _) in enumerate(conditions):
        summarize(name, results[k * len(SEEDS):(k + 1) * len(SEEDS)])


if __name__ == "__main__":
    main()
