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

Submitted programs (January 2025)
  - submission_replay: the submitted 8-queens program's rule (steepest descent, no sideways
    moves, the first strictly best neighbor in column-then-row order) replayed from the five
    starting boards listed in its report; every final board and final h must match the report.
    The 8-puzzle configuration it chose by hand, under its goal (blank bottom-right) and move
    order (blank up, down, left, right); the half-turn relabeling onto this article's goal; and
    the sampling arithmetic for 1 success in 5 runs.

Run: python tools/experiments/evolution/puzzles_examples.py
"""
import math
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


# ---------------------------------------------------------------- reference pass

def inversions(s):
    tiles = [t for t in s if t]
    return sum(1 for i in range(8) for j in range(i + 1, 8) if tiles[i] > tiles[j])


def puzzle_trace(s, h, seed=7):
    """Strict steepest descent on the 8-puzzle, random ties (random.Random(seed)).
    Rows: (state, h, sorted neighbor h values)."""
    rng = random.Random(seed)
    rows = []
    while True:
        scored = [(h(t), t) for t in neighbors(s)]
        best = min(v for v, _ in scored)
        rows.append((s, h(s), sorted(v for v, _ in scored)))
        if h(s) == 0 or best >= h(s):
            return rows
        s = rng.choice([t for v, t in scored if v == best])


def reference_pass(dist):
    from itertools import permutations
    from hill_climbing_puzzles import scramble, uniform_state
    print('\n== Reference pass (Nov 2026)')

    # A successful 8-queens run: the first seeded random board (seeds 0, 1, ...) from which
    # descent_trace (tie seed 7, as for EXAMPLE) reaches h = 0.
    seed = 0
    while True:
        board = random_queens(random.Random(seed))
        tr = descent_trace(board, 7)
        if tr[-1][0] == 0:
            break
        seed += 1
    print(f'8-queens successful run: seed {seed}, board {board}')
    for h, nt, best, mv, st in tr:
        print(f'    h {h:2d}  best neighbor {best:2d} ({nt} tied)  move {mv}  state {st}')
    assert seed == 28 and board == [1, 2, 2, 3, 2, 7, 6, 3]
    assert [r[0] for r in tr] == [10, 6, 4, 2, 0]
    assert [r[1] for r in tr[:-1]] == [1, 1, 2, 1]
    assert [r[3] for r in tr[:-1]] == [(2, 2, 5), (3, 3, 0), (1, 2, 7), (5, 7, 4)]
    assert tr[-1][4] == [1, 7, 5, 0, 2, 4, 6, 3] and queens_h(tr[-1][4]) == 0
    print('  lines of the start board:', lines(board))
    assert sum(comb(len(cs), 2) for _, _, cs in lines(board)) == 10

    # A successful 8-puzzle run under h1: the first instance of the depth-8 set (seed 2008,
    # as in hill_climbing_puzzles.py) at true distance >= 6 with h1 equal to that distance
    # from which strict descent (tie seed 7) reaches the goal.
    rng = random.Random(2008)
    inst = [scramble(rng, 8) for _ in range(1000)]
    for idx, s in enumerate(inst):
        if dist[s] >= 6 and h1(s) == dist[s]:
            tr = puzzle_trace(s, h1)
            if tr[-1][1] == 0:
                break
    print(f'8-puzzle successful run under h1: depth-8 instance {idx}, {show(s)}')
    for st, h, nb in tr:
        print(f'    {show(st)}  h1 {h}  distance {dist[st]}  h2 {h2(st)}  neighbor h1 {nb}')
    assert idx == 42 and s == (1, 4, 0, 6, 3, 2, 7, 8, 5)
    assert [r[1] for r in tr] == [8, 7, 6, 5, 4, 3, 2, 1, 0]
    assert all(dist[st] == h for st, h, _ in tr)           # h1 exact along the whole path
    assert all(nb.count(min(nb)) == 1 for _, _, nb in tr[:-1])   # one best move at every step
    assert [st.index(0) for st, _, _ in tr] == [2, 5, 8, 7, 6, 3, 4, 1, 0]

    # An 8-puzzle run that stops on a plateau of h1: the first instance of the uniform set.
    rng = random.Random(2999)
    u = uniform_state(rng)
    nb = sorted(h1(t) for t in neighbors(u))
    print(f'8-puzzle plateau stop under h1: {show(u)}, h1 {h1(u)}, distance {dist[u]},'
          f' h2 {h2(u)}, neighbor h1 {nb}, neighbor h2 {sorted(h2(t) for t in neighbors(u))}')
    assert u == (5, 3, 0, 4, 7, 6, 1, 8, 2) and h1(u) == 8 and dist[u] == 22 and nb == [8, 8]
    assert len(puzzle_trace(u, h1)) == 1

    # Parity. Exchanging tiles 1 and 2 changes the inversion count by exactly one, so it
    # pairs the arrangements of even and odd count; the reachable states are the even ones.
    even = 0
    for p in permutations(range(9)):
        q = list(p)
        i, j = q.index(1), q.index(2)
        q[i], q[j] = 2, 1
        assert abs(inversions(p) - inversions(q)) == 1
        even += inversions(p) % 2 == 0
    assert even == 181440 == len(dist)
    assert all(inversions(s) % 2 == 0 for s in dist)
    swapped = (0, 2, 1, 3, 4, 5, 6, 7, 8)
    assert inversions(swapped) == 1 and swapped not in dist
    # A horizontal move keeps the inversion count; a vertical move changes it by -2, 0 or +2.
    # Every move changes h2 by exactly 1 and h1 by at most 1; h2 >= h1 everywhere.
    changes = set()
    for s in dist:
        b = s.index(0)
        assert h2(s) >= h1(s)
        for t in neighbors(s):
            d = inversions(t) - inversions(s)
            if abs(t.index(0) - b) == 1:
                assert d == 0
            else:
                changes.add(d)
            assert abs(h2(t) - h2(s)) == 1 and abs(h1(t) - h1(s)) <= 1
    assert changes == {-2, 0, 2}
    print('  parity, move and heuristic checks passed over all 181,440 states')

    # Random restarts on 8-queens with the table's rounded figures (hand arithmetic on the page).
    for p, s_ok, s_fail, want in ((0.1402, 4.09, 3.05, 22.8), (0.9428, 19.16, 60.68, 22.8)):
        assert round(s_ok + (1 - p) / p * s_fail, 1) == want
    assert round(1 / 0.1402, 2) == 7.13
    print('  restart arithmetic checked')


def submission_replay(dist):
    print('\n== Submitted programs (January 2025)')

    def climb_first(board):
        board, h, steps = list(board), queens_h(board), 0
        while h > 0:
            best, best_h = None, h
            for c in range(N):
                for r in range(N):
                    if r != board[c]:
                        t = board.copy()
                        t[c] = r
                        if queens_h(t) < best_h:
                            best, best_h = t, queens_h(t)
            if best is None:
                break
            board, h, steps = best, best_h, steps + 1
        return board, h, steps

    # The report's Table I: start board, start h, final board, final h.
    table = [([2, 5, 7, 4, 2, 4, 0, 6], 7, [2, 5, 7, 4, 1, 3, 0, 6], 1),
             ([2, 3, 6, 1, 5, 2, 7, 3], 5, [2, 0, 6, 1, 5, 2, 7, 3], 2),
             ([2, 6, 5, 1, 4, 0, 7, 7], 3, [2, 6, 5, 1, 4, 0, 7, 3], 1),
             ([4, 3, 6, 2, 1, 4, 7, 7], 6, [0, 3, 6, 2, 1, 4, 7, 5], 2),
             ([1, 5, 1, 6, 5, 0, 7, 1], 8, [2, 5, 1, 6, 0, 3, 7, 4], 0)]
    for start, h0, final, hf in table:
        end, h, steps = climb_first(start)
        nb = [queens_h([r if i == c else end[i] for i in range(N)])
              for c in range(N) for r in range(N) if r != end[c]]
        print(f'  {start} h {h0} -> {end} h {h} in {steps} moves; best neighbor {min(nb)}')
        assert queens_h(start) == h0 and end == final and h == hf
        if h:
            assert min(nb) == h          # every stuck run stopped on a plateau
    # Counting pair by pair (same row, or same diagonal) gives the same h as the sum over
    # lines: no pair of queens in different columns shares both a row and a diagonal.
    rng = random.Random(1)
    for _ in range(2000):
        b = random_queens(rng)
        pairs = sum((b[i] == b[j]) + (abs(b[i] - b[j]) == j - i)
                    for i in range(N) for j in range(i + 1, N))
        assert pairs == queens_h(b)

    # The 8-puzzle configuration chosen by hand, under the submission's goal and move order.
    goal = (1, 2, 3, 4, 5, 6, 7, 8, 0)

    def mis(s):
        return sum(1 for i, t in enumerate(s) if t and t != goal[i])

    def sub_neighbors(s):
        b = s.index(0)
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            r, c = b // 3 + dr, b % 3 + dc
            if 0 <= r < 3 and 0 <= c < 3:
                t = list(s)
                t[b], t[3 * r + c] = t[3 * r + c], 0
                yield tuple(t)

    s, path = (1, 2, 3, 4, 0, 6, 7, 5, 8), []
    while mis(s):
        best = None
        for t in sub_neighbors(s):
            if mis(t) < (mis(best) if best else mis(s)):
                best = t
        if best is None:
            break
        s = best
        path.append(mis(s))
    print(f'  8-puzzle, hand-picked state: h1 path {path}, goal reached {s == goal}')
    assert path == [1, 0] and s == goal
    # A half turn with each tile t relabeled 9 - t maps the submission's goal onto this
    # article's goal (and back: the map is its own inverse) and preserves moves, h1 and h2.
    def turn(s):
        return tuple(0 if t == 0 else 9 - t for t in reversed(s))

    def manhattan(s):
        return sum(abs(i // 3 - (t - 1) // 3) + abs(i % 3 - (t - 1) % 3)
                   for i, t in enumerate(s) if t)
    assert turn(goal) == GOAL and turn(GOAL) == goal
    m = turn((1, 2, 3, 4, 0, 6, 7, 5, 8))
    assert dist[m] == 2 == h1(m) == h2(m)
    for x in dist:
        y = turn(x)
        assert mis(y) == h1(x) and manhattan(y) == h2(x)
        assert {turn(t) for t in neighbors(x)} == set(sub_neighbors(y))
    print('  half-turn relabeling checked on all 181,440 states')

    # Sampling: 1 success in 5 runs against the rerun's 14.68% (first ties, no sideways).
    def cdf(x, n, p):
        return math.fsum(comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(x + 1))

    def solve(f):
        lo, hi = 0.0, 1.0
        for _ in range(60):
            mid = (lo + hi) / 2
            lo, hi = (lo, mid) if f(mid) else (mid, hi)
        return hi
    cp_lo = solve(lambda p: 1 - cdf(0, 5, p) >= 0.025)
    cp_hi = solve(lambda p: cdf(1, 5, p) <= 0.025)
    p = 0.1468
    one = 5 * p * (1 - p) ** 4
    late = (1 - p) ** 9
    print(f'  1 of 5: Clopper-Pearson 95% {cp_lo:.2%} to {cp_hi:.2%};'
          f' P(exactly 1 of 5 | p = 14.68%) {one:.1%}; P(first success at run 10 or later) {late:.0%}')
    assert (round(cp_lo * 100, 1), round(cp_hi * 100, 1)) == (0.5, 71.6)
    assert round(one * 100, 1) == 38.9 and round(late * 100) == 24


if __name__ == '__main__':
    report_queens()
    dist = report_puzzle()
    reference_pass(dist)
    submission_replay(dist)
