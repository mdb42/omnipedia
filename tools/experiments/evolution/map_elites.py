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
    return final


def reference_pass(final=None):
    """Checks for the article's worked statements about the arm. final: the median filled
    cells per method (returned by main); without it (python map_elites.py --reference-only)
    the check of the quoted cell counts against the runs is skipped."""
    print('\n== Reference pass (Nov 2026)')
    k = np.arange(1, N_JOINTS + 1)

    def end(alpha):
        return np.array([LINK * np.cos(alpha * k).sum(), LINK * np.sin(alpha * k).sum()])

    # 1. q lies in [0, 1]: angles in [-pi, pi] have variance at most pi^2 (attained with half
    #    the joints at each end), and equal bends give q = 1 exactly.
    rng = np.random.default_rng(0)
    q, _ = evaluate(rng.random((100000, N_JOINTS)))
    assert q.min() >= 0.0 and q.max() <= 1.0
    q_ext, _ = evaluate(np.array([[0.0, 1.0] * (N_JOINTS // 2)]))
    assert abs(q_ext[0]) < 1e-12
    for deg in (-90, -15, 0, 15, 30, 100):
        q_eq, _ = evaluate(np.full((1, N_JOINTS), 0.5 + np.radians(deg) / (2 * np.pi)))
        assert abs(q_eq[0] - 1.0) < 1e-12
    # 2. The equal-bend curve: (1, 0) at 0, (-0.0833, 0.6330) at 15 degrees, the base at 30;
    #    its distance from the base falls all the way from 0 to 30 degrees; negative bends
    #    mirror it; beyond 30 degrees it stays within 0.23 of the base.
    assert np.allclose(end(0.0), (1.0, 0.0))
    assert np.allclose(end(np.radians(15)), (-0.0833, 0.6330), atol=5e-5)
    assert np.allclose(end(np.radians(30)), (0.0, 0.0), atol=1e-12)
    r = [np.hypot(*end(a)) for a in np.radians(np.linspace(0, 30, 3001))]
    assert all(r[i + 1] < r[i] for i in range(len(r) - 1))
    for deg in (5, 15, 40, 120):
        e, m = end(np.radians(deg)), end(np.radians(-deg))
        assert np.allclose(m, (e[0], -e[1]))
    far = max(np.hypot(*end(a)) for a in np.radians(np.linspace(30, 180, 15001)))
    assert 0.22 < far < 0.23
    print("equal bends: q = 1; end point (-0.0833, 0.6330) at 15 degrees; beyond 30 degrees "
          "at most %.4f from the base" % far)
    # 3. The repeated end point of the novelty example, and the cell counts quoted.
    d = sorted(np.hypot(8 - x, 3 - y) for x, y in [(8, 3), (6, 1), (3, 2), (1, 1), (2, 1), (1, 3)])
    assert round(sum(d[:3]) / 3, 3) == 2.642
    print("repeated end point: sparseness %.3f" % (sum(d[:3]) / 3))
    # 4. The cell counts quoted in the text, from the runs themselves.
    if final is None:
        print("(run without --reference-only to check the cell counts against the runs)")
    else:
        me, ga, reach = final["map-elites"], final["ga"], reachable_cells()
        assert (me, ga, reach) == (1800.0, 649.0, 2052), (me, ga, reach)
        assert 2.7 < me / ga < 2.8 and round(100 * me / reach) == 88 and round(100 * ga / reach) == 32
        print("median filled cells: MAP-Elites %.0f = %.2f x the GA's %.0f; %.0f%% and %.0f%% of "
              "the %d reachable" % (me, me / ga, ga, 100 * me / reach, 100 * ga / reach, reach))


if __name__ == "__main__":
    import sys
    reference_pass(None if "--reference-only" in sys.argv else main())
