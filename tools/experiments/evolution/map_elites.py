"""MAP-Elites against a fitness-driven GA and random sampling on the planar robotic arm.

Article: map-elites-and-novelty-search.

Benchmark (as in Vassiliades and Mouret, GECCO 2018, after Cully et al. 2015):
  A planar arm with n = 12 revolute joints, no joint limits, and links of length 1/n, so
  the end effector reaches every point of the closed unit disk. The genotype is
  x in [0, 1]^12; joint angles are y = 2 pi (x - 0.5), so y in [-pi, pi]^12.
  Behavior descriptor b(y): the end-effector position,
      b = ( sum_i l cos(y_1 + ... + y_i),  sum_i l sin(y_1 + ... + y_i) )  in [-1, 1]^2.
  Fitness f(y) = -(1/n) sum_i (y_i - mean(y))^2, the negative variance of the joint angles
  (straighter arms score higher). For QD-score the fitness is shifted to a non-negative
  quality q = 1 + f / pi^2 in [0, 1] (the variance of values in [-pi, pi] is at most pi^2);
  q orders solutions exactly as f does.

Archive: a 50 x 50 grid over [-1, 1]^2 (2,500 cells; cell index min(floor((b + 1) / 2 * 50),
49) per axis). Insertion rule (all methods): a candidate enters its cell if the cell is
empty or the candidate's q is strictly greater than the occupant's.

Methods (one numpy.random.default_rng(seed) per run, seeds 0..29, 100,000 evaluations each):
  map-elites  Mouret and Clune (2015), simple default version, in batches of 100: the first
              1,000 evaluations are uniform random genotypes; afterwards each batch draws 100
              parents uniformly with replacement from the filled cells (as the archive stands
              at the start of the batch), mutates each, evaluates the 100 children, and
              inserts them in order.
  ga          generational GA that maximizes q: population 100 of uniform random genotypes,
              then 999 generations of 100 children; parents by binary tournament (two drawn
              uniformly with replacement, the higher q wins, ties to the first); no
              crossover; elitism of one (if the previous best beats the worst child, it
              replaces that child, without re-evaluation). Every evaluated genotype is also
              offered to a grid archive for measurement only, as Mouret and Clune did for
              their control algorithms.
  random      100,000 uniform random genotypes, offered to a grid archive.
Mutation (map-elites and ga): x' = clip(x + N(0, 0.1^2 I), 0, 1), the isotropic Gaussian
operator with sigma = 0.1 used as a baseline by Vassiliades and Mouret (2018).

Reported over 30 seeds at 10,000, 50,000 and 100,000 evaluations: median [Q1, Q3] of
  coverage   filled cells / 2,500 (and the number of cells that intersect the unit disk,
             the most that any method can fill);
  QD-score   sum of q over filled cells (Pugh, Soros, Szerlip and Stanley 2015);
  mean q     QD-score / filled cells;
  max q      the best single solution.
Plus the number of seeds (paired by seed) in which map-elites beats ga on each measure.

Run: python map_elites.py  (about a minute with numpy).
"""

import numpy as np

N_JOINTS = 12
LINK = 1.0 / N_JOINTS
GRID = 50
SIGMA = 0.1
EVALS = 100_000
BATCH = 100
INIT = 1_000
SEEDS = range(30)
CHECKPOINTS = (10_000, 50_000, 100_000)


def evaluate(x):
    """x: (m, n) genotypes in [0, 1]. Returns (q, cell index) arrays of length m."""
    y = 2.0 * np.pi * (x - 0.5)
    cum = np.cumsum(y, axis=1)
    bx = LINK * np.cos(cum).sum(axis=1)
    by = LINK * np.sin(cum).sum(axis=1)
    q = 1.0 - y.var(axis=1) / np.pi ** 2
    ix = np.minimum(((bx + 1.0) / 2.0 * GRID).astype(int), GRID - 1)
    iy = np.minimum(((by + 1.0) / 2.0 * GRID).astype(int), GRID - 1)
    return q, ix * GRID + iy


class Archive:
    def __init__(self):
        self.q = np.full(GRID * GRID, -np.inf)
        self.x = np.zeros((GRID * GRID, N_JOINTS))

    def insert(self, xs, qs, cells):
        for x, q, c in zip(xs, qs, cells):
            if q > self.q[c]:
                self.q[c] = q
                self.x[c] = x

    def filled(self):
        return np.flatnonzero(np.isfinite(self.q))

    def stats(self):
        f = self.filled()
        qd = float(self.q[f].sum())
        return {"coverage": len(f) / GRID ** 2, "qd": qd,
                "mean_q": qd / len(f), "max_q": float(self.q[f].max())}


def mutate(rng, x):
    return np.clip(x + rng.normal(0.0, SIGMA, x.shape), 0.0, 1.0)


def run_map_elites(seed, checkpoints=CHECKPOINTS, snapshots=False):
    """With snapshots=True, each checkpoint also stores copies of the archive (q and x)."""
    rng = np.random.default_rng(seed)
    arch, out, used = Archive(), {}, 0
    while used < EVALS:
        if used < INIT:
            kids = rng.random((BATCH, N_JOINTS))
        else:
            f = arch.filled()
            parents = arch.x[f[rng.integers(0, len(f), BATCH)]]
            kids = mutate(rng, parents)
        q, c = evaluate(kids)
        arch.insert(kids, q, c)
        used += BATCH
        if used in checkpoints:
            out[used] = dict(arch.stats(), q=arch.q.copy(), x=arch.x.copy()) if snapshots else arch.stats()
    return out


def run_ga(seed, pop_size=100, checkpoints=CHECKPOINTS, snapshots=False):
    rng = np.random.default_rng(seed)
    arch, out = Archive(), {}
    pop = rng.random((pop_size, N_JOINTS))
    q, c = evaluate(pop)
    arch.insert(pop, q, c)
    used = pop_size
    while used < EVALS:
        a = rng.integers(0, pop_size, pop_size)
        b = rng.integers(0, pop_size, pop_size)
        winners = np.where(q[a] >= q[b], a, b)
        kids = mutate(rng, pop[winners])
        kq, kc = evaluate(kids)
        arch.insert(kids, kq, kc)
        used += pop_size
        best = int(np.argmax(q))
        worst = int(np.argmin(kq))
        if q[best] > kq[worst]:
            kids[worst], kq[worst] = pop[best], q[best]
        pop, q = kids, kq
        if used in checkpoints:
            out[used] = dict(arch.stats(), q=arch.q.copy(), x=arch.x.copy()) if snapshots else arch.stats()
    return out


def run_random(seed, checkpoints=CHECKPOINTS, snapshots=False):
    rng = np.random.default_rng(seed)
    arch, out, used = Archive(), {}, 0
    while used < EVALS:
        xs = rng.random((BATCH, N_JOINTS))
        q, c = evaluate(xs)
        arch.insert(xs, q, c)
        used += BATCH
        if used in checkpoints:
            out[used] = dict(arch.stats(), q=arch.q.copy(), x=arch.x.copy()) if snapshots else arch.stats()
    return out


def reachable_cells():
    edges = np.linspace(-1.0, 1.0, GRID + 1)
    n = 0
    for i in range(GRID):
        for j in range(GRID):
            nx = np.clip(0.0, edges[i], edges[i + 1])
            ny = np.clip(0.0, edges[j], edges[j + 1])
            n += nx * nx + ny * ny <= 1.0
    return int(n)


def summary(values):
    q1, med, q3 = np.percentile(values, [25, 50, 75])
    return f"{med:.4f} [{q1:.4f}, {q3:.4f}]"


def main():
    reach = reachable_cells()
    print(f"Planar arm, {N_JOINTS} joints; grid {GRID} x {GRID} = {GRID * GRID} cells, "
          f"{reach} of them intersect the unit disk ({reach / GRID ** 2:.4f} of the grid).")
    print(f"{EVALS:,} evaluations per run, seeds 0..{len(SEEDS) - 1}; "
          "median [Q1, Q3] over seeds.\n")
    runs = {name: [fn(s) for s in SEEDS]
            for name, fn in (("map-elites", run_map_elites), ("ga", run_ga),
                             ("random", run_random))}
    for cp in CHECKPOINTS:
        print(f"After {cp:,} evaluations")
        print(f"  {'method':<11} {'coverage':<27} {'QD-score':<30} {'mean q':<27} max q")
        for name, rs in runs.items():
            cells = [r[cp] for r in rs]
            cov = summary([s["coverage"] for s in cells])
            qd = summary([s["qd"] for s in cells])
            mq = summary([s["mean_q"] for s in cells])
            xq = summary([s["max_q"] for s in cells])
            print(f"  {name:<11} {cov:<27} {qd:<30} {mq:<27} {xq}")
        me, ga = runs["map-elites"], runs["ga"]
        wins = {k: sum(me[i][cp][k] > ga[i][cp][k] for i in range(len(SEEDS)))
                for k in ("coverage", "qd", "mean_q", "max_q")}
        print("  map-elites > ga in seeds: " +
              ", ".join(f"{k} {v}/{len(SEEDS)}" for k, v in wins.items()) + "\n")
    final = {name: np.median([r[EVALS]["coverage"] * GRID ** 2 for r in rs])
             for name, rs in runs.items()}
    print("Median filled cells at the end: " +
          ", ".join(f"{k} {v:.1f}" for k, v in final.items()) +
          f" (of {reach} reachable).")


if __name__ == "__main__":
    main()
