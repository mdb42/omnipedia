"""Hill climbing on 8-queens and the 8-puzzle (the CSC 742 first assignment, rebuilt).

Article: hill-climbing-8-queens-8-puzzle.

8-QUEENS, complete-state formulation (Russell and Norvig, 4th ed., sec. 4.1.1).
  A state has one queen in each column; state[c] is the row of the queen in column c.
  h = number of pairs of queens that attack each other, directly or indirectly
      = sum over rows and both diagonal directions of C(k, 2), k queens on the line.
  Successors: move one queen to another square in its column (8 x 7 = 56 successors).
  Steepest descent on h. Each step evaluates all 56 successors and takes one with the
  lowest h. Ties between equally good successors are broken either
    "random": uniformly at random among the best (seeded), or
    "first":  the first in a fixed order (column 0..7, then row 0..7).
  Without sideways moves the search stops when the best successor is not strictly better.
  With sideways moves it may also take a best successor of equal h, up to 100 consecutive
  such moves (the counter resets after each strict improvement).
  A step is one move. A run succeeds when h = 0.
  Experiment Q1: 30 batches (seeds 0..29) x 1,000 random starts per configuration. Also
  counts runs that ended because the sideways limit ran out, and runs that revisited a state
  during a stretch of sideways moves (with deterministic ties, a revisit means a cycle).
  Experiment Q2: random-restart hill climbing; each trial restarts from a fresh random state
  until a run succeeds. 10,000 trials per configuration (seed 1000).

8-PUZZLE. Goal: blank in the top-left corner, tiles 1..8 in reading order:
      _ 1 2 / 3 4 5 / 6 7 8      (state tuple (0,1,2,3,4,5,6,7,8), 0 = blank).
  h1 = misplaced tiles (blank not counted), h2 = sum of Manhattan distances.
  Exhaustive (breadth-first search from the goal over all 9!/2 = 181,440 reachable states):
    exact solution lengths, the number of states where h equals the true distance (each move
    changes h1 or h2 by at most 1, so strict descent can reach the goal only from such states),
    the share of moves that leave h1 or h2 unchanged, and the share of non-goal states with
    no strictly improving move (where hill climbing without sideways moves stops at once).
  Instances: 1,000 per scramble depth d in (4, 8, 16, 32, 64) (random walk of d moves that
    never undoes the previous move), plus 1,000 uniformly random solvable states (random
    permutation, kept if its inversion parity matches the goal's). Seed 2000 + d, and 2999.
  Hill climbing: steepest descent with random tie-breaking, on h1 and on h2, without sideways
    moves and with up to 100 consecutive sideways moves. The tie-breaking generator is seeded
    by instance set and heuristic only, so the two sideways settings see the same random
    choices; on h2 no move is ever sideways, and the two settings give identical results.
  A*: on the first 100 instances of each set, with h1 and with h2; checks every solution
    length against the breadth-first distances. Ties in f are broken by insertion order (a
    counter), so the run is deterministic.

Standard library only. Run: python tools/experiments/evolution/hill_climbing_puzzles.py
"""
import heapq
import random
import statistics
from collections import deque
from math import comb

N = 8
SIDEWAYS = 100


# ---------------------------------------------------------------- 8-queens

def queens_h(state):
    rows, d1, d2 = [0] * N, [0] * (2 * N - 1), [0] * (2 * N - 1)
    for c, r in enumerate(state):
        rows[r] += 1
        d1[r + c] += 1
        d2[r - c + N - 1] += 1
    return sum(comb(k, 2) for k in rows + d1 + d2)


def queens_climb(state, rng, sideways_limit, tie):
    """Steepest-descent hill climbing.

    Returns (solved, steps, sideways_moves_taken, ended_by_limit, revisited), where
    ended_by_limit means the run stopped because the sideways limit was used up and
    revisited means some state was visited twice during a run of sideways moves."""
    state = list(state)
    seen = set()
    ended_by_limit = revisited = False
    rows, d1, d2 = [0] * N, [0] * (2 * N - 1), [0] * (2 * N - 1)
    for c, r in enumerate(state):
        rows[r] += 1
        d1[r + c] += 1
        d2[r - c + N - 1] += 1
    h = sum(comb(k, 2) for k in rows + d1 + d2)
    steps = sideways_total = consecutive = 0
    while h > 0:
        best_delta, best = None, []
        for c in range(N):
            r0 = state[c]
            # attacks on the queen at (c, r0), excluding itself
            old = (rows[r0] - 1) + (d1[r0 + c] - 1) + (d2[r0 - c + N - 1] - 1)
            for r in range(N):
                if r == r0:
                    continue
                new = rows[r] + d1[r + c] + d2[r - c + N - 1]
                delta = new - old
                if best_delta is None or delta < best_delta:
                    best_delta, best = delta, [(c, r)]
                elif delta == best_delta:
                    best.append((c, r))
        if best_delta > 0:
            break
        if best_delta == 0:
            if consecutive >= sideways_limit:
                ended_by_limit = sideways_limit > 0
                break
            consecutive += 1
            sideways_total += 1
            if consecutive == 1:
                seen = {tuple(state)}
        else:
            consecutive = 0
        c, r = rng.choice(best) if tie == "random" else best[0]
        r0 = state[c]
        rows[r0] -= 1; d1[r0 + c] -= 1; d2[r0 - c + N - 1] -= 1
        rows[r] += 1; d1[r + c] += 1; d2[r - c + N - 1] += 1
        state[c] = r
        h += best_delta
        steps += 1
        if best_delta == 0:
            key = tuple(state)
            revisited = revisited or key in seen
            seen.add(key)
    assert h == queens_h(state)
    return h == 0, steps, sideways_total, ended_by_limit, revisited


def random_queens(rng):
    return [rng.randrange(N) for _ in range(N)]


def pct(x):
    return f"{100 * x:.2f}%"


def quart(xs):
    q1, med, q3 = statistics.quantiles(xs, n=4, method="inclusive")
    return f"median {med:g}, IQR {q1:g} to {q3:g}"


def queens_q1():
    print("=== 8-queens: steepest descent from random starts (30 batches x 1,000) ===")
    results = {}
    for sideways in (0, SIDEWAYS):
        for tie in ("random", "first"):
            batch_rates, ok_steps, fail_steps, sw = [], [], [], 0
            limit_ends = revisits = 0
            for seed in range(30):
                rng = random.Random(seed)
                solved_here = 0
                for _ in range(1000):
                    solved, steps, s, lim, rev = queens_climb(random_queens(rng), rng,
                                                              sideways, tie)
                    sw += s
                    limit_ends += lim
                    revisits += rev
                    if solved:
                        solved_here += 1
                        ok_steps.append(steps)
                    else:
                        fail_steps.append(steps)
                batch_rates.append(solved_here / 1000)
            n = len(ok_steps) + len(fail_steps)
            p = len(ok_steps) / n
            se = (p * (1 - p) / n) ** 0.5
            results[(sideways, tie)] = (p, statistics.mean(ok_steps), statistics.mean(fail_steps))
            print(f"sideways={sideways:3d} tie={tie:6s}: solved {len(ok_steps)}/{n} = {pct(p)}"
                  f" (95% CI {pct(p - 1.96 * se)} to {pct(p + 1.96 * se)});"
                  f" per-batch rate {quart([100 * b for b in batch_rates])} (%)")
            print(f"    mean steps: success {statistics.mean(ok_steps):.2f}"
                  f" (s.e. {statistics.stdev(ok_steps) / len(ok_steps) ** 0.5:.2f}),"
                  f" stuck {statistics.mean(fail_steps):.2f}"
                  f" (s.e. {statistics.stdev(fail_steps) / len(fail_steps) ** 0.5:.2f});"
                  f" sideways moves per run {sw / n:.2f}")
            if sideways:
                print(f"    runs ending because the sideways limit ran out: {limit_ends}"
                      f" ({pct(limit_ends / n)}); runs that revisited a state on a plateau:"
                      f" {revisits} ({pct(revisits / n)})")
    return results


def queens_q2(results):
    print("\n=== 8-queens: random-restart hill climbing (10,000 trials, random ties) ===")
    for sideways in (0, SIDEWAYS):
        p, s_ok, s_fail = results[(sideways, "random")]
        rng = random.Random(1000)
        runs_list, steps_list = [], []
        for _ in range(10000):
            runs = total = 0
            while True:
                runs += 1
                solved, steps, *_ = queens_climb(random_queens(rng), rng, sideways, "random")
                total += steps
                if solved:
                    break
            runs_list.append(runs)
            steps_list.append(total)
        print(f"sideways={sideways:3d}: predicted runs 1/p = {1 / p:.2f},"
              f" measured mean {statistics.mean(runs_list):.2f} ({quart(runs_list)},"
              f" max {max(runs_list)})")
        print(f"    predicted steps s_ok + (1-p)/p * s_fail = "
              f"{s_ok + (1 - p) / p * s_fail:.2f}, measured mean {statistics.mean(steps_list):.2f}"
              f" ({quart(steps_list)})")


# ---------------------------------------------------------------- 8-puzzle

GOAL = (0, 1, 2, 3, 4, 5, 6, 7, 8)
ADJ = [[j for j in range(9)
        if abs(i // 3 - j // 3) + abs(i % 3 - j % 3) == 1] for i in range(9)]


def neighbors(s):
    b = s.index(0)
    for j in ADJ[b]:
        t = list(s)
        t[b], t[j] = t[j], 0
        yield tuple(t)


def h1(s):
    return sum(1 for i, t in enumerate(s) if t and t != i)


def h2(s):
    return sum(abs(i // 3 - t // 3) + abs(i % 3 - t % 3) for i, t in enumerate(s) if t)


def bfs_distances():
    dist = {GOAL: 0}
    q = deque([GOAL])
    while q:
        s = q.popleft()
        for t in neighbors(s):
            if t not in dist:
                dist[t] = dist[s] + 1
                q.append(t)
    return dist


def puzzle_exhaustive(dist):
    print("\n=== 8-puzzle: exhaustive over all reachable states ===")
    print(f"reachable states {len(dist)}; maximum distance {max(dist.values())};"
          f" mean distance {statistics.mean(dist.values()):.2f}")
    for name, h in (("h1 misplaced", h1), ("h2 Manhattan", h2)):
        moves = flat = up = down = stuck = 0
        for s in dist:
            hs = h(s)
            improving = False
            for t in neighbors(s):
                d = h(t) - hs
                moves += 1
                if d == 0:
                    flat += 1
                elif d < 0:
                    down += 1
                    improving = True
                else:
                    up += 1
            if s != GOAL and not improving:
                stuck += 1
        exact = sum(1 for s, dd in dist.items() if dd > 0 and h(s) == dd)
        print(f"{name}: non-goal states where h equals the true distance: {exact}"
              f" ({pct(exact / (len(dist) - 1))})")
        print(f"{name}: of {moves} moves, {pct(flat / moves)} leave h unchanged,"
              f" {pct(down / moves)} lower it, {pct(up / moves)} raise it;"
              f" non-goal states with no improving move: {stuck}"
              f" ({pct(stuck / (len(dist) - 1))})")


def puzzle_climb(s, h, rng, sideways_limit):
    hs = h(s)
    steps = consecutive = 0
    while hs > 0:
        scored = [(h(t), t) for t in neighbors(s)]
        best_h = min(v for v, _ in scored)
        if best_h > hs:
            break
        if best_h == hs:
            if consecutive >= sideways_limit:
                break
            consecutive += 1
        else:
            consecutive = 0
        s = rng.choice([t for v, t in scored if v == best_h])
        hs = best_h
        steps += 1
    return hs == 0, steps


def scramble(rng, d):
    s, prev = GOAL, None
    for _ in range(d):
        options = [t for t in neighbors(s) if t != prev]
        prev, s = s, rng.choice(options)
    return s


def solvable(s):
    tiles = [t for t in s if t]
    inv = sum(1 for i in range(8) for j in range(i + 1, 8) if tiles[i] > tiles[j])
    return inv % 2 == 0          # the goal has 0 inversions


def uniform_state(rng):
    while True:
        s = list(range(9))
        rng.shuffle(s)
        if solvable(s):
            return tuple(s)


def astar(start, h):
    """A* graph search; returns (solution length, nodes expanded)."""
    counter = 0
    g = {start: 0}
    frontier = [(h(start), counter, start)]
    closed = set()
    while frontier:
        f, _, s = heapq.heappop(frontier)
        if s in closed:
            continue
        if s == GOAL:
            return g[s], len(closed)
        closed.add(s)
        for t in neighbors(s):
            gt = g[s] + 1
            if gt < g.get(t, 1 << 30):
                g[t] = gt
                counter += 1
                heapq.heappush(frontier, (gt + h(t), counter, t))
    raise ValueError("unsolvable")


def puzzle_experiments(dist):
    print("\n=== 8-puzzle: hill climbing and A* on random instances ===")
    sets = [(f"depth {d}", 2000 + d, d) for d in (4, 8, 16, 32, 64)] + [("uniform", 2999, None)]
    for label, seed, d in sets:
        rng = random.Random(seed)
        inst = [scramble(rng, d) if d else uniform_state(rng) for _ in range(1000)]
        assert all(s in dist for s in inst)
        opt = [dist[s] for s in inst]
        print(f"{label}: 1,000 instances, optimal length mean {statistics.mean(opt):.2f}"
              f" ({quart(opt)}), distinct states {len(set(inst))},"
              f" already solved {sum(1 for o in opt if o == 0)}")
        for name, h in (("h1", h1), ("h2", h2)):
            for sw in (0, SIDEWAYS):
                crng = random.Random(seed + (100 if name == "h1" else 200))
                res = [puzzle_climb(s, h, crng, sw) for s in inst]
                ok = [st for solved, st in res if solved]
                excess = [st - o for (solved, st), o in zip(res, opt) if solved]
                print(f"    hill climbing {name} sideways={sw:3d}: solved {len(ok)}/1000"
                      f" = {pct(len(ok) / 1000)}"
                      + (f"; mean steps when solved {statistics.mean(ok):.2f},"
                         f" mean excess over optimal {statistics.mean(excess):.2f}" if ok else ""))
        for name, h in (("h1", h1), ("h2", h2)):
            lengths, expanded = [], []
            for s in inst[:100]:
                L, e = astar(s, h)
                assert L == dist[s], "A* returned a non-optimal solution"
                lengths.append(L)
                expanded.append(e)
            print(f"    A* {name}: 100/100 solved, all optimal; mean length"
                  f" {statistics.mean(lengths):.2f}; nodes expanded mean"
                  f" {statistics.mean(expanded):.1f} ({quart(expanded)})")


if __name__ == "__main__":
    res = queens_q1()
    queens_q2(res)
    dist = bfs_distances()
    puzzle_exhaustive(dist)
    puzzle_experiments(dist)
