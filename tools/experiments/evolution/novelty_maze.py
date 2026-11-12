"""Novelty search against fitness-based search on a small deceptive maze.

Article: map-elites-and-novelty-search.

A simplified version of the maze experiment of Lehman and Stanley (2011). Their robot was a
neural network with rangefinders, evolved by NEAT. Here the genome is an open-loop path, so
the experiment isolates the one thing being compared: what selection rewards.

Maze. The arena is [0, 10] x [0, 10]. Walls are axis-aligned rectangles 0.3 thick: the
four outer walls, wall W1 along y = 3 from x = 0 to x = 8 (a gap on the right), and wall W2
along y = 6 from x = 2 to x = 10 (a gap on the left). The robot starts at (1, 1); the goal
is (9, 8.5). Heading east and north toward the goal leads through the right gap into the
corridor between the walls and ends under W2 at about (9, 5.85), 2.65 from the goal: a dead
end. The real route turns west along the corridor (to a distance of almost 9 from the
goal), north through the left gap, and east to the goal.

Robot. A point. The genome is 20 numbers u_k in [0, 1); step k moves 2 units in heading
2 pi u_k (40 units in all; the route to the goal is about 30), taken as 10 sub-steps of
0.2, less than the wall thickness, so no sub-step can pass through a wall. A sub-step that
would enter a wall is replaced by its x-only or y-only part if that is free (sliding along
the wall), otherwise the robot stays. The behavior is the end point (x, y).

Fitness: f = -d_g, minus the distance from end point to goal (Lehman and Stanley used
b_f - d_g; the constant does not change selection). Solved: d_g < 0.5.

Novelty: sparseness rho(x) = mean Euclidean distance to the k = 15 nearest behaviors among
the rest of the current population and the archive (Lehman and Stanley used squared
Euclidean distance; the nearest neighbors are the same). An individual whose rho exceeds
the threshold rho_min joins the archive. rho_min starts at 1.0; it is multiplied by 1.2
after a generation that added more than 4 individuals and by 0.95 after a generation that
added none (our rule, in the spirit of their dynamic threshold).

Algorithm (all three conditions identical except for the score used in selection):
population 100 of uniform random genomes; each generation, 99 children by binary tournament
on the score (two drawn uniformly with replacement, higher wins, ties to the first) and
Gaussian mutation of SD 0.05 on every gene (wrapped into [0, 1), since headings are
angles), plus one elite (the individual with the best score, carried over and re-scored).
Scores: fitness; novelty; or random (a uniform random number per individual per
generation, which makes selection random). Budget: 300 generations (30,000 evaluations);
a run stops when an individual solves the maze. 30 seeds per condition,
numpy.random.default_rng(seed).

Also prints a small worked example of the sparseness computation (k = 3).

Run: python novelty_maze.py
"""
import numpy as np

N_GENES = 20
STEP = 2.0
SUB = 10
START = np.array([1.0, 1.0])
GOAL = np.array([9.0, 8.5])
SOLVED = 0.5
POP = 100
GENS = 300
K_NN = 15
SD = 0.05
SEEDS = range(30)
T = 0.15  # half-thickness of walls
# rectangles (x0, y0, x1, y1)
WALLS = np.array([
    [-T, -T, 10 + T, T],            # south
    [-T, 10 - T, 10 + T, 10 + T],   # north
    [-T, -T, T, 10 + T],            # west
    [10 - T, -T, 10 + T, 10 + T],   # east
    [-T, 3 - T, 8, 3 + T],          # W1, gap on the right (x > 8)
    [2, 6 - T, 10 + T, 6 + T],      # W2, gap on the left (x < 2)
])


def blocked(p):
    """p: (m, 2). True where the point lies inside any wall rectangle."""
    x, y = p[:, 0:1], p[:, 1:2]
    inside = (x > WALLS[:, 0]) & (x < WALLS[:, 2]) & (y > WALLS[:, 1]) & (y < WALLS[:, 3])
    return inside.any(axis=1)


def simulate(genomes, keep_path=False):
    """genomes: (m, 20) in [0, 1). Returns end points (m, 2), and the paths (every sub-step)
    if asked."""
    m = genomes.shape[0]
    pos = np.tile(START, (m, 1))
    path = [pos.copy()] if keep_path else None
    for k in range(N_GENES):
        ang = 2 * np.pi * genomes[:, k]
        d = np.stack([np.cos(ang), np.sin(ang)], axis=1) * (STEP / SUB)
        for _ in range(SUB):
            cand = pos + d
            ok = ~blocked(cand)
            cx = pos + d * np.array([1.0, 0.0])
            cy = pos + d * np.array([0.0, 1.0])
            okx = ~blocked(cx) & ~ok
            oky = ~blocked(cy) & ~ok & ~okx
            pos = np.where(ok[:, None], cand, pos)
            pos = np.where(okx[:, None], cx, pos)
            pos = np.where(oky[:, None], cy, pos)
            if keep_path:
                path.append(pos.copy())
    return (pos, np.stack(path, axis=1)) if keep_path else pos


def sparseness(points, reference, k=K_NN, exclude_self=True):
    """Mean distance from each point to its k nearest neighbors in reference.
    If exclude_self, reference starts with the points themselves and each point's own
    entry is skipped."""
    d = np.sqrt(((points[:, None, :] - reference[None, :, :]) ** 2).sum(-1))
    if exclude_self:
        d[np.arange(len(points)), np.arange(len(points))] = np.inf
    kk = min(k, d.shape[1] - (1 if exclude_self else 0))
    return np.sort(d, axis=1)[:, :kk].mean(axis=1)


def run(seed, mode, record=False):
    """mode: 'fitness', 'novelty' or 'random'. Returns (evaluations used or None, log), where
    log holds the end points of every generation (if record), the novelty archive, and the
    genome that ended closest to the goal in the last generation evaluated."""
    rng = np.random.default_rng(seed)
    pop = rng.random((POP, N_GENES))
    archive = np.empty((0, 2))
    rho_min = 1.0
    ends_log = []
    used = 0
    for gen in range(GENS):
        ends = simulate(pop)
        used += POP
        if record:
            ends_log.append(ends.copy())
        dg = np.sqrt(((ends - GOAL) ** 2).sum(1))
        closest = pop[int(np.argmin(dg))]
        if (dg < SOLVED).any():
            return used, {"ends": ends_log, "archive": archive, "closest": closest}
        if mode == "fitness":
            score = -dg
        elif mode == "random":
            score = rng.random(POP)
        else:
            score = sparseness(ends, np.vstack([ends, archive]))
            add = score > rho_min
            archive = np.vstack([archive, ends[add]])
            if add.sum() > 4:
                rho_min *= 1.2
            elif add.sum() == 0:
                rho_min *= 0.95
        elite = pop[int(np.argmax(score))]
        a = rng.integers(0, POP, POP - 1)
        b = rng.integers(0, POP, POP - 1)
        win = np.where(score[a] >= score[b], a, b)
        kids = np.mod(pop[win] + rng.normal(0, SD, (POP - 1, N_GENES)), 1.0)
        pop = np.vstack([elite[None, :], kids])
    return None, {"ends": ends_log, "archive": archive, "closest": closest}


def worked_example():
    """Sparseness of two candidates against a small archive, k = 3."""
    archive = np.array([[1.0, 1.0], [2.0, 1.0], [1.0, 3.0], [3.0, 2.0], [6.0, 1.0]])
    cands = np.array([[2.0, 2.0], [8.0, 3.0]])
    print("Worked example, k = 3; archive:", archive.tolist())
    for c in cands:
        d = np.sqrt(((archive - c) ** 2).sum(1))
        order = np.argsort(d, kind="stable")
        print(f"  candidate {c.tolist()}: distances", np.round(d, 3).tolist(),
              "nearest 3:", np.round(d[order[:3]], 3).tolist(),
              f"rho = {d[order[:3]].mean():.3f}")
    # once Q = (8, 3) is archived, a later robot ending at the same point
    archive2 = np.vstack([archive, cands[1:]])
    d = np.sqrt(((archive2 - cands[1]) ** 2).sum(1))
    order = np.argsort(d, kind="stable")
    print(f"  after archiving {cands[1].tolist()}, a new robot ending there: nearest 3:",
          np.round(d[order[:3]], 3).tolist(), f"rho = {d[order[:3]].mean():.3f}")
    print()


def main():
    worked_example()
    print(f"Maze: start {START.tolist()}, goal {GOAL.tolist()}, solved within {SOLVED}; "
          f"population {POP}, at most {GENS} generations ({POP * GENS:,} evaluations); "
          f"{len(SEEDS)} seeds.\n")
    for mode in ("fitness", "novelty", "random"):
        res = [run(s, mode) for s in SEEDS]
        used = [u for u, _ in res]
        solved = [u for u in used if u is not None]
        line = f"{mode:<8} solved {len(solved)}/{len(SEEDS)}"
        if solved:
            q1, med, q3 = np.percentile(solved, [25, 50, 75])
            line += f"; evaluations to solve (solved runs) median {med:,.0f} [{q1:,.0f}, {q3:,.0f}]"
        print(line)
        # unsolved runs: where did the individual closest to the goal end up?
        ends = np.array([simulate(log["closest"][None, :])[0] for u, log in res if u is None])
        if len(ends):
            dg = np.sqrt(((ends - GOAL) ** 2).sum(1))
            q1, med, q3 = np.percentile(dg, [25, 50, 75])
            near_dead_end = np.mean(np.hypot(ends[:, 0] - 9.0, ends[:, 1] - 5.85) < 0.2)
            print(f"         unsolved runs: closest individual's distance to goal median {med:.3f} "
                  f"[{q1:.3f}, {q3:.3f}]; share ending within 0.2 of the dead end (9, 5.85): "
                  f"{near_dead_end:.2f}")


if __name__ == "__main__":
    main()
