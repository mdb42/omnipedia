"""NEAT: NeuroEvolution of Augmenting Topologies, from scratch (pure Python plus numpy).

Articles: neat-augmenting-topologies, speciation-in-neat.

An implementation of Stanley, K. O., and Miikkulainen, R. (2002). Evolving neural networks
through augmenting topologies. Evolutionary Computation, 10(2), 99-127. Every random choice
comes from one numpy Generator seeded by the caller, so a run is reproducible from its seed.
Networks are feed-forward only (the paper also allows recurrent links; XOR does not need them).

Parameters (Config defaults) and where they come from
-----------------------------------------------------
From the paper (section 4.1, the settings it used for XOR and the pole-balancing tasks with a
population of 150):
    pop_size = 150; c1 = 1.0, c2 = 1.0, c3 = 0.4; delta_t = 3.0;
    a species whose maximum fitness has not improved for 15 generations does not reproduce;
    the champion of each species with more than 5 networks is copied unchanged;
    80% chance that a genome's weights are mutated, then each weight is uniformly perturbed
    (90%) or replaced by a new random value (10%);
    75% chance that an inherited gene is disabled if it is disabled in either parent;
    25% of offspring come from mutation without crossover; interspecies mating rate 0.001;
    add-node probability 0.03, add-connection probability 0.05;
    sigmoid 1 / (1 + exp(-4.9 x)) at every non-input node;
    N = 1 in the compatibility distance when both genomes have fewer than 20 genes (section 3.3);
    footnote 2: if the population's best fitness has not improved for more than 20
    generations, only the top two species reproduce.
XOR task (section 4.2): 2 inputs, 1 bias input fixed at 1.0, 1 output; the initial genomes
connect both inputs and the bias to the output (3 genes, random weights); fitness is
(4 - sum of |output - target|)^2.

Not specified by the paper; choices made here (documented, adjustable in Config):
    initial and replacement weights uniform in [-weight_init, weight_init] = [-2, 2];
    perturbation uniform in [-weight_perturb, weight_perturb] = [-0.5, 0.5], no clamping;
    the fraction of each species allowed to reproduce: the top survival_fraction = 0.2
    (at least one member), parents drawn uniformly from these survivors;
    offspring of crossover are also mutated (same mutation rules as mutation-only offspring);
    the three mutations are applied independently in this order: add node (0.03),
    add connection (0.05), weights (0.8);
    add connection picks uniformly among all absent feed-forward links (target hidden or
    output, no cycle); add node picks uniformly among enabled connections;
    offspring counts are proportional to each species' summed adjusted fitness, rounded by
    the largest-remainder method so that they total pop_size;
    the species holding the current champion is exempt from the 15-generation stagnation rule
    (a departure: the paper states no exception);
    after the footnote-2 rule fires, the population's stagnation counter restarts from 0;
    when parents have equal fitness, each disjoint or excess gene is inherited with
    probability 0.5 (the paper's Figure 4 says such genes are then "inherited randomly");
    an inherited gene whose enabling would close a cycle is inherited disabled;
    interspecies partner: a random survivor of a random other reproducing species;
    XOR counts as solved when every output is on the correct side of 0.5.
Innovation numbers follow section 3.2: a global counter, plus a table of the structural
innovations made in the current generation so that identical mutations in one generation share
numbers. The add-node table is keyed by the innovation number of the split connection.

Reproducibility across Python versions: sums of floating-point values that feed a decision (the
mean weight difference in the compatibility distance, and the species' adjusted fitness sums)
use math.fsum, which is correctly rounded on every version. The built-in sum() changed in
Python 3.12 (compensated summation), and with it a few long runs took a different course
under Python 3.11 than under 3.13: with delta_t = 4.0, seeds 0 and 24, and with exclusive
mutations, seed 18. With math.fsum the two versions agree on every run of neat_xor.py,
neat_worked.py, speciation.py and speciation_worked.py (checked November 2026).

API (stable; other scripts import it)
-------------------------------------
Config                      dataclass of all parameters (defaults as above). Ablation switches:
                            speciation (False: one species, no sharing), crossover_rate
                            (1 - mutate_only_prob; set mutate_only_prob = 1.0 for no mating),
                            initial ("minimal" | "random" | "hidden_layer") with
                            initial_hidden (layer size for "hidden_layer"; max hidden for
                            "random", where each genome gets 1..initial_hidden hidden nodes
                            and each feed-forward link with probability 0.5).
                            Sensitivity options: perturb_dist ("uniform" | "gaussian"),
                            weight_max (None or a clamp), exclusive_mutations (False: the
                            three mutations are independent; True: add node, else add
                            connection, else weights). Defaults leave behavior unchanged.
ConnGene(innov, src, dst, weight, enabled)
Genome                      .nodes {id: "input"|"bias"|"output"|"hidden"},
                            .conns {innov: ConnGene}, .fitness, .copy(),
                            .hidden_count(), .enabled_count(), .activate(inputs)
                            (inputs: array of shape (n_inputs,) or (k, n_inputs); returns
                            outputs of shape (n_outputs,) or (k, n_outputs)).
InnovationTracker           global counters plus the per-generation table.
distance_terms(a, b)        -> (E, D, W_bar, n_matching, N_larger) for two genomes.
compatibility_distance(a, b, cfg) -> delta = c1 E / N + c2 D / N + c3 W_bar.
crossover(p1, p2, rng, cfg) -> child Genome (fitter parent decided from .fitness).
Species                     .id, .members, .representative, .best_fitness, .stagnant,
                            .created, .adjusted_sum.
Population(cfg, n_inputs, n_outputs, seed)
    .speciate()             assign self.genomes to species (public for the speciation article).
    .run(evaluate, max_generations) -> RunResult. evaluate(genome) -> (fitness, solved).
                            Stops at the first genome that solves the task.
    .history                list of GenerationStats, one per evaluated generation.
GenerationStats             generation, evaluations, n_species, species_sizes {id: size},
                            best_fitness, mean_fitness, best_hidden.
RunResult                   solved, generations (1-based generation of the solution, or the
                            number evaluated), evaluations (genomes evaluated up to and
                            including the solver), winner (Genome or None), history.
xor_evaluate(genome)        the paper's XOR fitness and the solved test above.
run_xor(seed, cfg=None, max_generations=1000) -> RunResult.

Run: python tools/experiments/evolution/neat.py   (a short self-check on one seed)
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
import math

import numpy as np


# ----------------------------------------------------------------------------- parameters

@dataclass
class Config:
    pop_size: int = 150
    c1: float = 1.0
    c2: float = 1.0
    c3: float = 0.4
    delta_t: float = 3.0
    small_genome: int = 20            # N = 1 if both genomes have fewer genes than this
    stagnation_limit: int = 15        # species: generations without improvement
    population_stagnation: int = 20   # whole population: "more than 20 generations"
    elite_min_size: int = 5           # champion copied if species has more than this
    p_weight_mutation: float = 0.8
    p_perturb: float = 0.9            # else replace with a new random value
    weight_init: float = 2.0
    weight_perturb: float = 0.5
    p_disable_inherited: float = 0.75
    mutate_only_prob: float = 0.25
    interspecies_rate: float = 0.001
    p_add_node: float = 0.03
    p_add_conn: float = 0.05
    sigmoid_slope: float = 4.9
    survival_fraction: float = 0.2
    speciation: bool = True
    initial: str = "minimal"          # "minimal" | "random" | "hidden_layer"
    initial_hidden: int = 10
    # sensitivity options (defaults reproduce the choices documented above)
    perturb_dist: str = "uniform"     # "uniform" in [-p, p] | "gaussian" with sd p
    weight_max: float | None = None   # clamp weights to [-weight_max, weight_max] if set
    exclusive_mutations: bool = False # add node, else add connection, else weights


# ----------------------------------------------------------------------------- genome

@dataclass
class ConnGene:
    innov: int
    src: int
    dst: int
    weight: float
    enabled: bool = True


@dataclass(eq=False)
class Genome:
    nodes: dict            # node id -> "input" | "bias" | "output" | "hidden"
    conns: dict            # innovation number -> ConnGene
    fitness: float = 0.0
    _net: object = field(default=None, repr=False, compare=False)

    def copy(self) -> "Genome":
        return Genome(dict(self.nodes),
                      {k: replace(g) for k, g in self.conns.items()},
                      self.fitness)

    def hidden_count(self) -> int:
        return sum(1 for t in self.nodes.values() if t == "hidden")

    def enabled_count(self) -> int:
        return sum(1 for g in self.conns.values() if g.enabled)

    def max_innov(self) -> int:
        return max(self.conns) if self.conns else -1

    def activate(self, inputs, slope: float = 4.9):
        if self._net is None or self._net[0] != slope:
            self._net = (slope, _compile(self))
        return _run(self._net[1], np.asarray(inputs, dtype=float), slope)


def _topological_order(nodes, edges):
    """Kahn's algorithm; returns None if the enabled edges contain a cycle."""
    indeg = {n: 0 for n in nodes}
    out = {n: [] for n in nodes}
    for s, d in edges:
        indeg[d] += 1
        out[s].append(d)
    ready = sorted(n for n in nodes if indeg[n] == 0)
    order = []
    while ready:
        n = ready.pop(0)
        order.append(n)
        for d in out[n]:
            indeg[d] -= 1
            if indeg[d] == 0:
                ready.append(d)
    return order if len(order) == len(nodes) else None


def _reaches(edges, start, goal):
    """True if goal is reachable from start along the given (src, dst) edges."""
    out = {}
    for s, d in edges:
        out.setdefault(s, []).append(d)
    stack, seen = [start], {start}
    while stack:
        n = stack.pop()
        if n == goal:
            return True
        for d in out.get(n, ()):
            if d not in seen:
                seen.add(d)
                stack.append(d)
    return False


def _compile(genome):
    edges = [(g.src, g.dst) for g in genome.conns.values() if g.enabled]
    order = _topological_order(list(genome.nodes), edges)
    if order is None:
        raise ValueError("genome has a cycle among enabled connections")
    incoming = {n: [] for n in genome.nodes}
    for g in genome.conns.values():
        if g.enabled:
            incoming[g.dst].append((g.src, g.weight))
    inputs = sorted(n for n, t in genome.nodes.items() if t == "input")
    bias = [n for n, t in genome.nodes.items() if t == "bias"]
    outputs = sorted(n for n, t in genome.nodes.items() if t == "output")
    steps = [(n, incoming[n]) for n in order if genome.nodes[n] in ("hidden", "output")]
    return inputs, bias, outputs, steps


def _run(net, x, slope):
    inputs, bias, outputs, steps = net
    single = x.ndim == 1
    X = x[None, :] if single else x
    vals = {n: X[:, i] for i, n in enumerate(inputs)}
    for b in bias:
        vals[b] = np.ones(X.shape[0])
    for n, inc in steps:
        s = np.zeros(X.shape[0])
        for src, w in inc:
            s = s + w * vals[src]
        vals[n] = 1.0 / (1.0 + np.exp(-slope * s))
    out = np.stack([vals[n] for n in outputs], axis=1)
    return out[0] if single else out


# ----------------------------------------------------------------------------- innovations

class InnovationTracker:
    def __init__(self, next_innov=0, next_node=0):
        self.next_innov = next_innov
        self.next_node = next_node
        self.table = {}

    def new_generation(self):
        self.table = {}

    def conn(self, src, dst):
        key = ("conn", src, dst)
        if key not in self.table:
            self.table[key] = self.next_innov
            self.next_innov += 1
        return self.table[key]

    def node(self, split_innov):
        key = ("node", split_innov)
        if key not in self.table:
            self.table[key] = self.fresh_node()
        return self.table[key]

    def fresh_node(self):
        nid = self.next_node
        self.next_node += 1
        a, b = self.next_innov, self.next_innov + 1
        self.next_innov += 2
        return nid, a, b


# ----------------------------------------------------------------------------- distance

def distance_terms(a: Genome, b: Genome):
    """Excess E, disjoint D, mean |weight difference| of matching genes (disabled included),
    number of matching genes, and N = number of genes in the larger genome."""
    ka, kb = set(a.conns), set(b.conns)
    match = ka & kb
    cut = min(a.max_innov(), b.max_innov())
    nonmatch = ka ^ kb
    excess = sum(1 for k in nonmatch if k > cut)
    disjoint = len(nonmatch) - excess
    wbar = (math.fsum(abs(a.conns[k].weight - b.conns[k].weight) for k in match) / len(match)
            if match else 0.0)
    return excess, disjoint, wbar, len(match), max(len(ka), len(kb))


def compatibility_distance(a: Genome, b: Genome, cfg: Config) -> float:
    e, d, wbar, _, n = distance_terms(a, b)
    if n < cfg.small_genome:
        n = 1
    return cfg.c1 * e / n + cfg.c2 * d / n + cfg.c3 * wbar


# ----------------------------------------------------------------------------- variation

def _rand_weight(rng, cfg):
    return float(rng.uniform(-cfg.weight_init, cfg.weight_init))


def crossover(p1: Genome, p2: Genome, rng, cfg: Config) -> Genome:
    """Genes aligned by innovation number. Matching genes come from either parent at random;
    disjoint and excess genes come from the fitter parent (both, each with probability 0.5,
    if the fitnesses are equal)."""
    if p2.fitness > p1.fitness:
        p1, p2 = p2, p1
    equal = p1.fitness == p2.fitness
    nodes = {n: t for n, t in p1.nodes.items() if t != "hidden"}
    child_genes = []
    for k in sorted(set(p1.conns) | set(p2.conns)):
        g1, g2 = p1.conns.get(k), p2.conns.get(k)
        if g1 is not None and g2 is not None:
            src = g1 if rng.random() < 0.5 else g2
            disabled_somewhere = (not g1.enabled) or (not g2.enabled)
        else:
            src = g1 if g1 is not None else g2
            if g1 is None and not equal:
                continue                 # gene only in the less fit parent
            if equal and rng.random() >= 0.5:
                continue
            disabled_somewhere = not src.enabled
        gene = replace(src)
        if disabled_somewhere:
            gene.enabled = not (rng.random() < cfg.p_disable_inherited)
        child_genes.append(gene)
    # node genes: all nodes referenced by the child's connections
    all_nodes = {**p2.nodes, **p1.nodes}
    for g in child_genes:
        nodes[g.src] = all_nodes[g.src]
        nodes[g.dst] = all_nodes[g.dst]
    # an enabled gene that would close a cycle is inherited disabled
    edges = []
    for g in child_genes:
        if g.enabled:
            if _reaches(edges, g.dst, g.src):
                g.enabled = False
            else:
                edges.append((g.src, g.dst))
    return Genome(nodes, {g.innov: g for g in child_genes})


def mutate_add_node(genome: Genome, rng, tracker: InnovationTracker):
    enabled = [g for k, g in sorted(genome.conns.items()) if g.enabled]
    if not enabled:
        return
    old = enabled[int(rng.integers(len(enabled)))]
    nid, ia, ib = tracker.node(old.innov)
    if nid in genome.nodes or ia in genome.conns or ib in genome.conns:
        nid, ia, ib = tracker.fresh_node()
    old.enabled = False
    genome.nodes[nid] = "hidden"
    genome.conns[ia] = ConnGene(ia, old.src, nid, 1.0, True)
    genome.conns[ib] = ConnGene(ib, nid, old.dst, old.weight, True)


def mutate_add_conn(genome: Genome, rng, tracker: InnovationTracker, cfg: Config):
    existing = {(g.src, g.dst) for g in genome.conns.values()}
    enabled = [(g.src, g.dst) for g in genome.conns.values() if g.enabled]
    ids = sorted(genome.nodes)
    cands = []
    for s in ids:
        for d in ids:
            if s == d or genome.nodes[d] in ("input", "bias") or (s, d) in existing:
                continue
            if _reaches(enabled, d, s):
                continue                 # would close a cycle
            cands.append((s, d))
    if not cands:
        return
    s, d = cands[int(rng.integers(len(cands)))]
    k = tracker.conn(s, d)
    if k in genome.conns:                # numbering collision; take a fresh number
        k = tracker.next_innov
        tracker.next_innov += 1
    genome.conns[k] = ConnGene(k, s, d, _rand_weight(rng, cfg), True)


def mutate_weights(genome: Genome, rng, cfg: Config):
    for k in sorted(genome.conns):
        g = genome.conns[k]
        if rng.random() < cfg.p_perturb:
            if cfg.perturb_dist == "gaussian":
                g.weight += float(rng.normal(0.0, cfg.weight_perturb))
            else:
                g.weight += float(rng.uniform(-cfg.weight_perturb, cfg.weight_perturb))
        else:
            g.weight = _rand_weight(rng, cfg)
        if cfg.weight_max is not None:
            g.weight = min(cfg.weight_max, max(-cfg.weight_max, g.weight))


def mutate(genome: Genome, rng, tracker: InnovationTracker, cfg: Config):
    if cfg.exclusive_mutations:
        if rng.random() < cfg.p_add_node:
            mutate_add_node(genome, rng, tracker)
        elif rng.random() < cfg.p_add_conn:
            mutate_add_conn(genome, rng, tracker, cfg)
        elif rng.random() < cfg.p_weight_mutation:
            mutate_weights(genome, rng, cfg)
        genome._net = None
        return
    if rng.random() < cfg.p_add_node:
        mutate_add_node(genome, rng, tracker)
    if rng.random() < cfg.p_add_conn:
        mutate_add_conn(genome, rng, tracker, cfg)
    if rng.random() < cfg.p_weight_mutation:
        mutate_weights(genome, rng, cfg)
    genome._net = None


# ----------------------------------------------------------------------------- population

@dataclass(eq=False)
class Species:
    id: int
    representative: Genome
    created: int
    members: list = field(default_factory=list)
    best_fitness: float = -math.inf
    stagnant: int = 0
    adjusted_sum: float = 0.0


@dataclass
class GenerationStats:
    generation: int
    evaluations: int
    n_species: int
    species_sizes: dict
    best_fitness: float
    mean_fitness: float
    best_hidden: int


@dataclass
class RunResult:
    solved: bool
    generations: int
    evaluations: int
    winner: Genome | None
    history: list


class Population:
    def __init__(self, cfg: Config, n_inputs: int, n_outputs: int, seed: int):
        self.cfg = cfg
        self.rng = np.random.default_rng(seed)
        self.n_inputs, self.n_outputs = n_inputs, n_outputs
        self.input_ids = list(range(n_inputs))
        self.bias_id = n_inputs
        self.output_ids = list(range(n_inputs + 1, n_inputs + 1 + n_outputs))
        self.tracker = InnovationTracker(0, n_inputs + 1 + n_outputs)
        self.species: list[Species] = []
        self.next_species_id = 0
        self.generation = 0
        self.evaluations = 0
        self.history: list[GenerationStats] = []
        self.best_ever = -math.inf
        self.pop_stagnant = 0
        self.genomes = [self._initial_genome() for _ in range(cfg.pop_size)]

    # -- initial population
    def _base_nodes(self):
        nodes = {i: "input" for i in self.input_ids}
        nodes[self.bias_id] = "bias"
        nodes.update({o: "output" for o in self.output_ids})
        return nodes

    def _initial_genome(self) -> Genome:
        cfg, rng, tr = self.cfg, self.rng, self.tracker
        nodes = self._base_nodes()
        sources = self.input_ids + [self.bias_id]
        links = []
        if cfg.initial == "minimal":
            links = [(s, o) for o in self.output_ids for s in sources]
        elif cfg.initial == "hidden_layer":
            hidden = [self.output_ids[-1] + 1 + j for j in range(cfg.initial_hidden)]
            for h in hidden:
                nodes[h] = "hidden"
            links = [(s, h) for h in hidden for s in sources]
            links += [(h, o) for o in self.output_ids for h in hidden + [self.bias_id]]
        elif cfg.initial == "random":
            k = int(rng.integers(1, cfg.initial_hidden + 1))
            hidden = [self.output_ids[-1] + 1 + j for j in range(k)]
            for h in hidden:
                nodes[h] = "hidden"
            cand = [(s, h) for h in hidden for s in sources]
            cand += [(a, b) for i, a in enumerate(hidden) for b in hidden[i + 1:]]
            cand += [(h, o) for o in self.output_ids for h in hidden]
            cand += [(s, o) for o in self.output_ids for s in sources]
            links = [c for c in cand if rng.random() < 0.5]
            for o in self.output_ids:        # every output gets at least one input link
                if not any(d == o for _, d in links):
                    links.append((sources[int(rng.integers(len(sources)))], o))
        else:
            raise ValueError(cfg.initial)
        if cfg.initial in ("hidden_layer", "random"):
            top = max(n for n in nodes)
            tr.next_node = max(tr.next_node, top + 1)
        conns = {}
        for s, d in links:
            k = tr.conn(s, d)
            conns[k] = ConnGene(k, s, d, _rand_weight(rng, cfg), True)
        return Genome(nodes, conns)

    # -- speciation
    def speciate(self):
        cfg = self.cfg
        for sp in self.species:
            sp.members = []
        for g in self.genomes:
            placed = False
            for sp in self.species:
                if not cfg.speciation or \
                        compatibility_distance(g, sp.representative, cfg) < cfg.delta_t:
                    sp.members.append(g)
                    placed = True
                    break
            if not placed:
                sp = Species(self.next_species_id, g, self.generation, [g])
                self.next_species_id += 1
                self.species.append(sp)
        self.species = [sp for sp in self.species if sp.members]

    # -- one generation
    def _evaluate(self, evaluate):
        for i, g in enumerate(self.genomes):
            fit, solved = evaluate(g)
            g.fitness = fit
            self.evaluations += 1
            if solved:
                return g, i + 1
        return None, len(self.genomes)

    def _record(self, n_evaluated):
        done = self.genomes[:n_evaluated]
        fits = [g.fitness for g in done]
        best = max(done, key=lambda g: g.fitness)
        self.history.append(GenerationStats(
            self.generation, self.evaluations, len(self.species),
            {sp.id: len(sp.members) for sp in self.species},
            max(fits), float(np.mean(fits)), best.hidden_count()))

    def _allocate(self, eligible):
        total = math.fsum(sp.adjusted_sum for sp in eligible)
        n = self.cfg.pop_size
        if total <= 0:
            quotas = [n / len(eligible)] * len(eligible)
        else:
            quotas = [n * sp.adjusted_sum / total for sp in eligible]
        counts = [int(math.floor(q)) for q in quotas]
        order = sorted(range(len(eligible)), key=lambda i: (-(quotas[i] - counts[i]), i))
        for i in order[: n - sum(counts)]:
            counts[i] += 1
        return counts

    def _reproduce(self):
        cfg, rng = self.cfg, self.rng
        champion = max(self.genomes, key=lambda g: g.fitness)
        # species statistics, fitness sharing, stagnation
        for sp in self.species:
            mx = max(m.fitness for m in sp.members)
            if mx > sp.best_fitness:
                sp.best_fitness, sp.stagnant = mx, 0
            else:
                sp.stagnant += 1
            sp.adjusted_sum = math.fsum(m.fitness / len(sp.members) for m in sp.members)
        if champion.fitness > self.best_ever:
            self.best_ever, self.pop_stagnant = champion.fitness, 0
        else:
            self.pop_stagnant += 1
        eligible = [sp for sp in self.species
                    if sp.stagnant < cfg.stagnation_limit
                    or any(m is champion for m in sp.members)]
        if self.pop_stagnant > cfg.population_stagnation:
            eligible = sorted(eligible, key=lambda sp: -sp.best_fitness)[:2]
            self.pop_stagnant = 0
        counts = self._allocate(eligible)
        survivors = {}
        for sp in eligible:
            ranked = sorted(sp.members, key=lambda g: -g.fitness)
            keep = max(1, int(math.ceil(cfg.survival_fraction * len(ranked))))
            survivors[sp.id] = ranked[:keep]
        self.tracker.new_generation()
        new = []
        for sp, n in zip(eligible, counts):
            if n == 0:
                continue
            surv = survivors[sp.id]
            if len(sp.members) > cfg.elite_min_size:
                new.append(surv[0].copy())
                n -= 1
            for _ in range(n):
                if rng.random() < cfg.mutate_only_prob:
                    child = surv[int(rng.integers(len(surv)))].copy()
                else:
                    p1 = surv[int(rng.integers(len(surv)))]
                    others = [o for o in eligible if o is not sp]
                    if others and rng.random() < cfg.interspecies_rate:
                        osp = others[int(rng.integers(len(others)))]
                        osurv = survivors[osp.id]
                        p2 = osurv[int(rng.integers(len(osurv)))]
                    else:
                        p2 = surv[int(rng.integers(len(surv)))]
                    child = crossover(p1, p2, rng, cfg)
                mutate(child, rng, self.tracker, cfg)
                new.append(child)
        # representatives for the next generation: a random member of this generation
        alive = {sp.id for sp in eligible}
        self.species = [sp for sp in self.species if sp.id in alive]
        for sp in self.species:
            sp.representative = sp.members[int(rng.integers(len(sp.members)))]
        self.genomes = new

    def run(self, evaluate, max_generations: int = 1000) -> RunResult:
        while self.generation < max_generations:
            self.generation += 1
            winner, n_evaluated = self._evaluate(evaluate)
            self.speciate()
            self._record(n_evaluated)
            if winner is not None:
                return RunResult(True, self.generation, self.evaluations, winner, self.history)
            self._reproduce()
        return RunResult(False, self.generation, self.evaluations, None, self.history)


# ----------------------------------------------------------------------------- XOR

XOR_X = np.array([[0.0, 0.0], [0.0, 1.0], [1.0, 0.0], [1.0, 1.0]])
XOR_Y = np.array([0.0, 1.0, 1.0, 0.0])


def xor_evaluate(genome: Genome, slope: float = 4.9):
    out = genome.activate(XOR_X, slope)[:, 0]
    err = float(np.sum(np.abs(out - XOR_Y)))
    solved = bool(np.all((out >= 0.5) == (XOR_Y == 1.0)))
    return (4.0 - err) ** 2, solved


def run_xor(seed: int, cfg: Config | None = None, max_generations: int = 1000) -> RunResult:
    cfg = cfg or Config()
    pop = Population(cfg, 2, 1, seed)
    return pop.run(lambda g: xor_evaluate(g, cfg.sigmoid_slope), max_generations)


if __name__ == "__main__":
    r = run_xor(0)
    print(f"seed 0: solved={r.solved} generations={r.generations} "
          f"evaluations={r.evaluations} hidden={r.winner.hidden_count() if r.winner else None} "
          f"enabled={r.winner.enabled_count() if r.winner else None} "
          f"species at end={r.history[-1].n_species}")
