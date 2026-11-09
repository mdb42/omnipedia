"""Island model genetic algorithms against a panmictic GA, and takeover in structured populations.

Article: island-model-genetic-algorithms.

Part 1. Panmictic GA against island GAs with the same total population and evaluations.

Problems (both as bit strings; the GA maximizes):
  rastrigin  Rastrigin's function, 10 variables, each a 10-bit Gray-coded block decoded to
             an integer u in 0..1023 and mapped to x = -5.12 + 0.01 u (so x in [-5.12,
             5.11] and x = 0 is representable); f = 100 + sum(x^2 - 10 cos(2 pi x)), to be
             minimized (the GA maximizes -f); optimum 0. L = 100 bits. As in Whitley, Rana
             and Heckendorn (1999).
  deceptive  Whitley, Rana and Heckendorn's (1999) 40-bit function: 10 copies of their
             fully deceptive order-4 subfunction (f(1111) = 30, f(0000) = 28, ..., f(0111) =
             0), subfunction i (i = 0..9) reading bits i, i+10, i+20, i+30 in that order;
             maximized, optimum 300.

The GA in every deme (one numpy.random.default_rng(seed) per run, seeds 0..29): generational;
binary tournament selection (two members drawn uniformly with replacement, the fitter wins,
ties to the first); consecutive mating-pool pairs cross with probability 0.9 by two-point
crossover (cut points c1 < c2 drawn uniformly from 1..L-1, distinct; bits c1..c2-1
swapped); bit-flip mutation with probability 1/L; elitism of one (the deme's best parent
replaces the first child). Total population 240, 250 generations, so 240 x 251 = 60,240
evaluations in every configuration (migrants are copied with their fitness and cost no
evaluations).

Configurations:
  panmictic   one population of 240;
  isolated    8 islands of 30, no migration;
  ring        8 islands of 30; every tau generations, island i sends copies of its 2 best
              members to island (i + 1) mod 8, where they replace the 2 worst;
  random      as ring, but at each migration event every island receives the 2 best of
              one source island drawn uniformly from the other 7, independently;
  complete    every tau generations, every island receives a copy of the best member of
              each of the other 7 islands, replacing its 7 worst.
  tau in (1, 5, 25, 100). All emigrants are chosen before any island is changed.

Reported over 30 seeds: median [Q1, Q3] of the best value in the final population
(Rastrigin: lowest f; deceptive: highest f), the number of runs that reached the optimum,
and the median gene diversity of the final population, H = mean over loci of 2p(1-p),
where p is the frequency of 1 at the locus over all 240 members (0 means every locus
fixed, 0.5 is the maximum).

Part 2. Takeover time (selection only). 256 individuals; one has fitness 1, the others 0.
Each generation every slot draws a binary tournament from its neighbourhood (two members
drawn uniformly with replacement, the slot's own occupant included) and takes the winner if
it is strictly fitter than the occupant; all slots update synchronously. Neighbourhoods:
  panmictic   the whole population;
  island      the slot's own island (8 islands of 32); every tau generations each island
              sends a copy of its best member to the next island on a ring, replacing a
              member with fitness 0 if it has one; tau in (1, 5, 20);
  cellular    the slot itself and its 4 nearest neighbours (von Neumann, "L5") on a
              toroidal grid, 16 x 16 or 4 x 64.
The best individual starts in a uniformly random slot. Takeover time: generations until
all 256 slots hold the best. 30 seeds; median [Q1, Q3].

Run: python tools/experiments/evolution/island_model.py   (about two minutes, uses all cores)
"""
import os
from multiprocessing import Pool

import numpy as np

TOTAL = 240
ISLANDS = 8
GENS = 250
SEEDS = range(30)
PC = 0.9
TAUS = (1, 5, 25, 100)

# ---------------------------------------------------------------- problems

DECEPTIVE_TABLE = {
    "1111": 30, "0000": 28, "0111": 0, "1011": 2, "1101": 4, "1110": 6, "1100": 8,
    "1010": 10, "1001": 12, "0110": 14, "0101": 16, "0011": 18, "1000": 20, "0100": 22,
    "0010": 24, "0001": 26,
}
DEC_LOOKUP = np.array([DECEPTIVE_TABLE[format(v, "04b")] for v in range(16)], dtype=np.int64)


def deceptive(pop):
    """pop: (..., 40) uint8. Returns fitness to maximize."""
    idx = (pop[..., 0:10].astype(np.int64) * 8 + pop[..., 10:20] * 4
           + pop[..., 20:30] * 2 + pop[..., 30:40])
    return DEC_LOOKUP[idx].sum(axis=-1).astype(float)


GRAY_W = 2 ** np.arange(9, -1, -1)


def rastrigin_value(pop):
    """pop: (..., 100) uint8, 10 Gray-coded 10-bit blocks. Returns Rastrigin f (minimize)."""
    g = pop.reshape(pop.shape[:-1] + (10, 10)).astype(np.int64)
    b = np.bitwise_xor.accumulate(g, axis=-1)          # Gray to binary, MSB first
    u = (b * GRAY_W).sum(axis=-1)
    x = -5.12 + 0.01 * u
    return 100.0 + (x * x - 10.0 * np.cos(2 * np.pi * x)).sum(axis=-1)


PROBLEMS = {
    "rastrigin": (100, lambda p: -rastrigin_value(p), 0.0),
    "deceptive": (40, deceptive, 300.0),
}

# ---------------------------------------------------------------- GA


def generation(pop, fit, rng, fitness):
    m, d, length = pop.shape
    a = rng.integers(0, d, (m, d))
    b = rng.integers(0, d, (m, d))
    rows = np.arange(m)[:, None]
    win = np.where(fit[rows, a] >= fit[rows, b], a, b)
    parents = pop[rows, win]                                  # (m, d, L)
    p1, p2 = parents[:, 0::2], parents[:, 1::2]
    npairs = d // 2
    c1 = rng.integers(1, length, (m, npairs))
    c2 = rng.integers(1, length - 1, (m, npairs))
    c2 = np.where(c2 >= c1, c2 + 1, c2)                      # distinct, uniform pair
    c = np.sort(np.stack([c1, c2], axis=-1), axis=-1)
    pos = np.arange(length)
    mask = (pos >= c[..., 0:1]) & (pos < c[..., 1:2])
    mask &= (rng.random((m, npairs)) < PC)[..., None]
    k1 = np.where(mask, p2, p1)
    k2 = np.where(mask, p1, p2)
    kids = np.empty_like(pop)
    kids[:, 0::2], kids[:, 1::2] = k1, k2
    flips = rng.random(kids.shape) < 1.0 / length
    kids ^= flips.astype(np.uint8)
    best = fit.argmax(axis=1)
    kids[:, 0] = pop[np.arange(m), best]
    kfit = fitness(kids)
    return kids, kfit


def migrate(pop, fit, rng, topology):
    m, d, _ = pop.shape
    order = np.argsort(-fit, axis=1, kind="stable")          # best first
    if topology in ("ring", "random"):
        if topology == "ring":
            src = (np.arange(m) - 1) % m
        else:
            src = np.array([rng.choice([j for j in range(m) if j != i]) for i in range(m)])
        em_idx = order[:, :2]
        em = pop[np.arange(m)[:, None], em_idx][src]
        em_fit = fit[np.arange(m)[:, None], em_idx][src]
        worst = order[:, -2:]
    else:  # complete
        bests = pop[np.arange(m), order[:, 0]]
        best_fit = fit[np.arange(m), order[:, 0]]
        em = np.stack([np.delete(bests, i, axis=0) for i in range(m)])
        em_fit = np.stack([np.delete(best_fit, i) for i in range(m)])
        worst = order[:, -(m - 1):]
    rows = np.arange(m)[:, None]
    pop[rows, worst] = em
    fit[rows, worst] = em_fit


def run(args):
    problem, config, tau, seed = args
    length, fitness, _ = PROBLEMS[problem]
    rng = np.random.default_rng(seed)
    m = 1 if config == "panmictic" else ISLANDS
    pop = rng.integers(0, 2, (m, TOTAL // m, length), dtype=np.uint8)
    fit = fitness(pop)
    for g in range(1, GENS + 1):
        pop, fit = generation(pop, fit, rng, fitness)
        if config not in ("panmictic", "isolated") and g % tau == 0:
            migrate(pop, fit, rng, config)
    flat = pop.reshape(-1, length)
    p = flat.mean(axis=0)
    h = float(np.mean(2 * p * (1 - p)))
    best = float(fit.max())
    return (-best if problem == "rastrigin" else best), h


def part1(pool):
    configs = [("panmictic", 0), ("isolated", 0)]
    configs += [(t, tau) for t in ("ring", "random", "complete") for tau in TAUS]
    for problem in PROBLEMS:
        opt = PROBLEMS[problem][2]
        word = "lowest f" if problem == "rastrigin" else "highest f"
        print(f"Part 1. {problem}: best in final population ({word}), 30 seeds, "
              f"{TOTAL} individuals, {GENS} generations")
        print("  configuration        median   [Q1, Q3]            optimum  diversity H")
        for config, tau in configs:
            res = pool.map(run, [(problem, config, tau, s) for s in SEEDS])
            best = np.array([r[0] for r in res])
            h = np.array([r[1] for r in res])
            q1, med, q3 = np.percentile(best, [25, 50, 75])
            hits = int(np.sum(np.abs(best - opt) < 1e-9))
            name = config if tau == 0 else f"{config}, tau={tau}"
            print(f"  {name:20s} {med:7.2f}   [{q1:6.2f}, {q3:6.2f}]   {hits:5d}/30   {np.median(h):.3f}")
        print()

# ---------------------------------------------------------------- takeover


def takeover(args):
    kind, param, seed = args
    rng = np.random.default_rng(seed)
    n = 256
    fit = np.zeros(n, dtype=np.int8)
    fit[rng.integers(n)] = 1
    if kind == "panmictic":
        neigh = None
    elif kind == "island":
        size = n // ISLANDS
        isl = np.arange(n) // size
    else:
        rows, cols = param
        r, c = np.divmod(np.arange(n), cols)
        neigh = np.stack([r * cols + c, ((r - 1) % rows) * cols + c, ((r + 1) % rows) * cols + c,
                          r * cols + (c - 1) % cols, r * cols + (c + 1) % cols], axis=1)
    g = 0
    while fit.min() == 0:
        g += 1
        if kind == "panmictic":
            a, b = rng.integers(0, n, n), rng.integers(0, n, n)
        elif kind == "island":
            base = isl * size
            a, b = base + rng.integers(0, size, n), base + rng.integers(0, size, n)
        else:
            a = neigh[np.arange(n), rng.integers(0, 5, n)]
            b = neigh[np.arange(n), rng.integers(0, 5, n)]
        win = np.maximum(fit[a], fit[b])
        fit = np.maximum(fit, win)
        if kind == "island" and g % param == 0:
            f = fit.reshape(ISLANDS, size)
            has_best = f.max(axis=1) == 1
            new = f.copy()
            for i in range(ISLANDS):
                j = (i + 1) % ISLANDS
                if has_best[i] and new[j].min() == 0:
                    new[j, np.argmin(new[j])] = 1
            fit = new.reshape(-1)
    return g


def part2(pool):
    print("Part 2. Takeover time, 256 individuals, selection only, 30 seeds")
    cases = [("panmictic", None, "panmictic")]
    cases += [("cellular", (16, 16), "cellular L5, 16 x 16"), ("cellular", (4, 64), "cellular L5, 4 x 64")]
    cases += [("island", tau, f"8 islands of 32, ring, tau={tau}") for tau in (1, 5, 20)]
    for kind, param, label in cases:
        t = np.array(pool.map(takeover, [(kind, param, s) for s in SEEDS]))
        q1, med, q3 = np.percentile(t, [25, 50, 75])
        print(f"  {label:32s} median {med:6.1f}  [{q1:.1f}, {q3:.1f}]")


def main():
    with Pool(os.cpu_count()) as pool:
        part1(pool)
        part2(pool)


if __name__ == "__main__":
    main()
