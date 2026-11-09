"""Worked examples for the article hill-climbing-8-queens-8-puzzle, using the functions of
hill_climbing_puzzles.py.

8-queens
  - EXAMPLE: the first seeded random board (random.Random(seed), seeds 0, 1, ...) with h = 17,
    the value of Russell and Norvig's Figure 4.3(a) example (their board is not reproduced;
    this one is ours). Reported: the queens on each attacked line with their C(k, 2)
    contributions, the h value of all 56 neighbors, and a steepest-descent trace from it
    with random tie-breaking (random.Random(7)).
  - LOCAL_MIN: the first board, over seeded random starts (descent_trace with the same seed),
    at which strict steepest descent stops with h = 1 and every one of its 56 neighbors has
    h >= 2 (a strict local minimum, not a plateau).
  - The distribution of h at the end of the failed runs among the 30 x 1,000 runs of
    experiment Q1 (no sideways moves, random ties).

8-puzzle (breadth-first distances from the goal over all 181,440 reachable states)
  - For each true distance d: number of states, mean h1 and h2, and the share of states with
    no strictly improving move under h1 and under h2; the same share by the square of the
    blank (corner, edge, centre).
  - PUZZLE_EXAMPLE: a state at distance 12 that is a local minimum of h2 (the first in BFS
    order), with h1, h2 and the true distance of the state and of each neighbor.

Run: python tools/experiments/evolution/puzzles_examples.py
"""
import random
from collections import Counter
from math import comb

from hill_climbing_puzzles import (GOAL, N, bfs_distances, h1, h2, neighbors, queens_climb,
                                   queens_h, random_queens)

# ---------------------------------------------------------------- 8-queens


def lines(state):
    """Every row or diagonal holding two or more queens: (kind, index, [columns])."""
    groups = {}
    for c, r in enumerate(state):
        for kind, key in (('row', r), ('diag /', r - c), ('diag \\', r + c)):
            groups.setdefault((kind, key), []).append(c)
    return [(k, i, cs) for (k, i), cs in sorted(groups.items()) if len(cs) > 1]


def neighbor_h(state):
    """8 x 8 grid: grid[r][c] = h after moving the queen of column c to row r (None where
    the queen already is)."""
    grid = [[None] * N for _ in range(N)]
    for c in range(N):
        for r in range(N):
            if r != state[c]:
                s = list(state)
                s[c] = r
                grid[r][c] = queens_h(s)
    return grid


def find_board(h_target):
    seed = 0
    while True:
        s = random_queens(random.Random(seed))
        if queens_h(s) == h_target:
            return seed, s
        seed += 1


EXAMPLE_SEED, EXAMPLE = find_board(17)


def descent_trace(state, seed=7):
    """Steepest descent, random ties, no sideways moves. Rows: (h, number of best moves,
    best h, chosen move (column, from row, to row))."""
    rng = random.Random(seed)
    state = list(state)
    rows = []
    while True:
        g = neighbor_h(state)
        h = queens_h(state)
        cand = [(g[r][c], c, r) for c in range(N) for r in range(N) if g[r][c] is not None]
        best = min(v for v, _, _ in cand)
        ties = [(c, r) for v, c, r in cand if v == best]
        if best >= h:
            rows.append((h, len(ties), best, None, list(state)))
            return rows
        c, r = rng.choice(ties)
        rows.append((h, len(ties), best, (c, state[c], r), list(state)))
        state[c] = r


def find_local_min():
    seed = 0
    while True:
        rng = random.Random(seed)
        s = random_queens(rng)
        for row in descent_trace(s, seed):
            pass
        final = row[4]
        if queens_h(final) == 1 and min(v for r in neighbor_h(final) for v in r if v is not None) > 1:
            return seed, final
        seed += 1


LOCAL_MIN_SEED, LOCAL_MIN = find_local_min()


def final_h_distribution():
    """Same random boards and the same generator use as experiment Q1, with a climber that
    returns its final state, to tabulate h at the local minima where failed runs stop."""
    counts = Counter()
    solved = 0
    for seed in range(30):
        rng = random.Random(seed)
        for _ in range(1000):
            final = climb_final(random_queens(rng), rng)
            h = queens_h(final)
            counts[h] += 1
            solved += h == 0
            if h > 0:
                best = min(v for row in neighbor_h(final) for v in row if v is not None)
                FLAT['plateau' if best == h else 'strict'] += 1
    return counts, solved


FLAT = Counter()   # failed runs: stopped on a plateau (a neighbor of equal h) or a strict minimum


def climb_final(state, rng):
    """queens_climb of hill_climbing_puzzles.py with sideways_limit 0 and random ties,
    returning the final state; it draws from rng exactly as queens_climb does."""
    state = list(state)
    while queens_h(state) > 0:
        h = queens_h(state)
        best_delta, best = None, []
        rows, d1, d2 = [0] * N, [0] * (2 * N - 1), [0] * (2 * N - 1)
        for c, r in enumerate(state):
            rows[r] += 1
            d1[r + c] += 1
            d2[r - c + N - 1] += 1
        for c in range(N):
            r0 = state[c]
            old = (rows[r0] - 1) + (d1[r0 + c] - 1) + (d2[r0 - c + N - 1] - 1)
            for r in range(N):
                if r == r0:
                    continue
                delta = rows[r] + d1[r + c] + d2[r - c + N - 1] - old
                if best_delta is None or delta < best_delta:
                    best_delta, best = delta, [(c, r)]
                elif delta == best_delta:
                    best.append((c, r))
        if best_delta >= 0:
            break
        c, r = rng.choice(best)
        state[c] = r
        assert queens_h(state) == h + best_delta
    return state


def report_queens():
    print(f'EXAMPLE (seed {EXAMPLE_SEED}): rows by column {EXAMPLE}, h = {queens_h(EXAMPLE)}')
    tot = 0
    for kind, i, cs in lines(EXAMPLE):
        tot += comb(len(cs), 2)
        print(f'  {kind:7s} {i:3d}: columns {cs} -> C({len(cs)},2) = {comb(len(cs), 2)}')
    print(f'  total {tot}')
    g = neighbor_h(EXAMPLE)
    print('  neighbor h (row 7 at top):')
    for r in range(N - 1, -1, -1):
        print('   ', ' '.join(' Q' if g[r][c] is None else f'{g[r][c]:2d}' for c in range(N)))
    vals = [v for row in g for v in row if v is not None]
    print(f'  best neighbor h {min(vals)}, {vals.count(min(vals))} moves tie; mean neighbor h'
          f' {sum(vals) / len(vals):.2f}')
    print('  steepest-descent trace (seed 7):')
    for h, nt, best, mv, st in descent_trace(EXAMPLE):
        print(f'    h {h:2d}  best neighbor {best:2d} ({nt} tied)  move {mv}')
    print(f'\nLOCAL_MIN (seed {LOCAL_MIN_SEED}): {LOCAL_MIN}, h = {queens_h(LOCAL_MIN)}')
    for kind, i, cs in lines(LOCAL_MIN):
        print(f'  {kind} {i}: columns {cs}')
    g = neighbor_h(LOCAL_MIN)
    for r in range(N - 1, -1, -1):
        print('   ', ' '.join(' Q' if g[r][c] is None else f'{g[r][c]:2d}' for c in range(N)))
    vals = [v for row in g for v in row if v is not None]
    print(f'  min neighbor h {min(vals)} ({vals.count(min(vals))} moves)')
    counts, solved = final_h_distribution()
    print(f'\nQ1 replay, no sideways, random ties: solved {solved}/30000;'
          f' final h of all runs: {dict(sorted(counts.items()))}')
    fails = sum(v for k, v in counts.items() if k > 0)
    print('  among failures: ' + ', '.join(f'h={k}: {v / fails:.2%}' for k, v in sorted(counts.items()) if k))
    print(f"  failures on a plateau {FLAT['plateau']} ({FLAT['plateau'] / fails:.2%}), at a strict local minimum {FLAT['strict']}")


# ---------------------------------------------------------------- 8-puzzle

def by_distance(dist):
    rows = {}
    for s, d in dist.items():
        r = rows.setdefault(d, [0, 0, 0, 0, 0])
        r[0] += 1
        r[1] += h1(s)
        r[2] += h2(s)
        if d > 0:
            r[3] += all(h1(t) >= h1(s) for t in neighbors(s))
            r[4] += all(h2(t) >= h2(s) for t in neighbors(s))
    return {d: (r[0], r[1] / r[0], r[2] / r[0], r[3] / r[0], r[4] / r[0]) for d, r in sorted(rows.items())}


def puzzle_example(dist, d=12):
    for s, dd in dist.items():
        if dd == d and all(h2(t) > h2(s) for t in neighbors(s)):
            return s


def show(s):
    return ' / '.join(' '.join('_' if v == 0 else str(v) for v in s[i:i + 3]) for i in (0, 3, 6))


def report_puzzle(dist=None):
    dist = dist or bfs_distances()
    print('\n8-puzzle by true distance d: states, mean h1, mean h2, share stuck h1, share stuck h2')
    for d, (n, m1, m2, s1, s2) in by_distance(dist).items():
        print(f'  d={d:2d}: {n:6d}  {m1:5.2f}  {m2:5.2f}  {s1:6.1%}  {s2:6.1%}')
    for name, h in (('h1', h1), ('h2', h2)):
        by_blank = {}
        for st, d in dist.items():
            if d:
                b = st.index(0)
                kind = 'corner' if b in (0, 2, 6, 8) else 'centre' if b == 4 else 'edge'
                r = by_blank.setdefault(kind, [0, 0])
                r[0] += 1
                r[1] += all(h(t) >= h(st) for t in neighbors(st))
        print(f'  {name} share with no improving move by blank square: '
              + ', '.join(f'{k} {v[1] / v[0]:.1%} of {v[0]}' for k, v in sorted(by_blank.items())))
    s = puzzle_example(dist)
    print(f'PUZZLE_EXAMPLE {show(s)}: h1 {h1(s)}, h2 {h2(s)}, distance {dist[s]}')
    for t in neighbors(s):
        print(f'  neighbor {show(t)}: h1 {h1(t)}, h2 {h2(t)}, distance {dist[t]}')
    return dist


if __name__ == '__main__':
    report_queens()
    report_puzzle()
