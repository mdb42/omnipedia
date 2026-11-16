"""Worked examples for the article hill-climbing (and the 1-D landscape reused by
escaping-local-optima and its demo).

1. A 1-D integer landscape on x = 0..60 (LANDSCAPE_1D), piecewise linear with integer
   values: a local maximum, a shoulder, the global maximum, a flat local maximum and a
   local maximum at the boundary. Neighbors of x are x - 1 and x + 1. Strict steepest ascent
   moves to the higher neighbor (lower x on ties) while it is strictly higher. Reported: the
   end point of every start, the basins, and the exact probability that a hill climber with
   up to 100 consecutive sideways moves (random choice among equally good best neighbors)
   crosses the shoulder.

2. A 2-D grid landscape, 25 x 25, integer heights (GRID_2D): four Gaussian hills plus a
   gentle tilt so that no two neighbors are equal away from the peaks. Neighbors: up,
   right, down, left (in that order). Steepest ascent takes the highest neighbor (first in
   that order on ties); first improvement scans in that order and takes the first neighbor
   strictly higher. Both are deterministic, so both are run from all 625 starts to get their
   basins. A start where the two rules end on different peaks is traced step by step.

3. kroA100 (see hill_climbing.py): the four variants from the seed-0 start, with the tour
   length recorded after every step against evaluations used, for the convergence figure.

4. The ridge f(x, y) = (x + y) - 10 (x - y)^2 on 0..10 x 0..10: checks that every diagonal
   point is a local maximum under one-coordinate moves.

Run: python tools/experiments/evolution/hill_climbing_examples.py
"""
import numpy as np

# ---------------------------------------------------------------- 1. the 1-D landscape

KNOTS_1D = [(0, 3), (8, 11), (14, 5), (20, 11), (26, 11), (36, 21), (42, 15), (45, 18),
            (50, 18), (56, 12), (60, 16)]
X1 = np.arange(61)
LANDSCAPE_1D = np.interp(X1, [k for k, _ in KNOTS_1D], [v for _, v in KNOTS_1D]).astype(int)
FEATURES_1D = {8: 'local maximum', 20: 'shoulder (x = 20 to 26)', 36: 'global maximum',
               45: 'flat local maximum (x = 45 to 50)', 60: 'local maximum at the edge'}


def strict_end_1d(x, f=LANDSCAPE_1D):
    """Strict steepest ascent on the 1-D landscape (lower x on ties). Returns (end, path)."""
    path = [x]
    n = len(f)
    while True:
        nb = [y for y in (x - 1, x + 1) if 0 <= y < n]
        best = max(nb, key=lambda y: (f[y], -y))
        if f[best] <= f[x]:
            return x, path
        x = best
        path.append(x)


def shoulder_crossing_probability(limit=100, f=LANDSCAPE_1D, lo=20, hi=26):
    """Exact probability that a climber arriving at x = lo (the left end of the shoulder)
    reaches x = hi + 1 within `limit` consecutive sideways moves, choosing uniformly among
    the best neighbors. On the shoulder, x = lo has one best neighbor (lo + 1, equal); interior
    points have two equal neighbors; x = hi has a strictly better neighbor (hi + 1)."""
    p = np.zeros(hi - lo + 1)
    p[0] = 1.0
    crossed = 0.0
    for _ in range(limit + 1):
        crossed += p[-1]          # at x = hi the next move is a strict improvement
        q = np.zeros_like(p)
        q[1] += p[0]
        for i in range(1, len(p) - 1):
            q[i - 1] += p[i] / 2
            q[i + 1] += p[i] / 2
        p = q
    return crossed


def sideways_success_1d(limit=100, f=LANDSCAPE_1D, target=36):
    """Exact probability, for each start x, that steepest ascent with up to `limit`
    consecutive sideways moves (uniform choice among the best neighbors, the counter reset
    by every strict improvement) ends at `target`. Computed by propagating the distribution
    over (x, consecutive sideways count)."""
    n = len(f)
    out = np.zeros(n)
    for x0 in range(n):
        dist = {(x0, 0): 1.0}
        done = 0.0
        while dist:
            nxt = {}
            for (x, c), p in dist.items():
                nb = [y for y in (x - 1, x + 1) if 0 <= y < n]
                b = max(f[y] for y in nb)
                if b < f[x] or (b == f[x] and c >= limit):
                    if x == target:
                        done += p
                    continue
                best = [y for y in nb if f[y] == b]
                c2 = c + 1 if b == f[x] else 0
                for y in best:
                    nxt[(y, c2)] = nxt.get((y, c2), 0.0) + p / len(best)
            dist = nxt
        out[x0] = done
    return out


def report_1d():
    f = LANDSCAPE_1D
    print('1-D landscape values:', ' '.join(str(v) for v in f))
    ends = {}
    for x in X1:
        e, path = strict_end_1d(int(x))
        ends.setdefault(e, []).append(int(x))
    for e, xs in sorted(ends.items()):
        print(f'  ends at x = {e:2d} (f = {f[e]:2d}): starts {xs[0]}..{xs[-1]} ({len(xs)} starts)')
    win = len([x for x in X1 if strict_end_1d(int(x))[0] == 36])
    print(f'  strict steepest ascent reaches the global maximum from {win}/61 starts = {win / 61:.4f}')
    pc = shoulder_crossing_probability()
    print(f'  with up to 100 sideways moves, crossing probability from x = 20: {pc:.6f}')
    # expected number of sideways moves to cross with no budget: P(cross by step k) increments
    mean = sum((1 - shoulder_crossing_probability(k)) for k in range(0, 5000))
    print(f'  expected sideways moves from x = 20 to x = 26 with no budget: {mean:.3f}')
    # starts that reach the shoulder: those that end at 20..25 under strict ascent
    shoulder = sum(len(v) for e, v in ends.items() if 20 <= e <= 25)
    print(f'  starts that stop on the shoulder under strict ascent: {shoulder}')
    s = sideways_success_1d()
    print('  exact success with up to 100 sideways moves, by start:',
          ' '.join(f'{x}:{v:.4f}' for x, v in enumerate(s) if 0 < v < 1))
    print(f'  success over a uniform start: {s.mean():.4f} ({s.sum():.3f} of 61 starts)')


# ---------------------------------------------------------------- 2. the 2-D landscape

G = 25
HILLS = [((5, 18), 60, 3.6), ((17, 19), 80, 3.2), ((11, 6), 100, 4.0), ((21, 6), 55, 2.6)]
MOVES = [(0, 1, 'up'), (1, 0, 'right'), (0, -1, 'down'), (-1, 0, 'left')]


def grid_2d():
    xs, ys = np.meshgrid(np.arange(G), np.arange(G), indexing='ij')
    z = 0.3 * xs + 0.2 * ys
    for (cx, cy), h, s in HILLS:
        z = z + h * np.exp(-((xs - cx) ** 2 + (ys - cy) ** 2) / (2 * s * s))
    return np.rint(z * 10).astype(int)     # f[x, y], heights 0.1 apart scaled to integers


GRID_2D = grid_2d()


def nbrs_2d(x, y):
    for dx, dy, name in MOVES:
        u, v = x + dx, y + dy
        if 0 <= u < G and 0 <= v < G:
            yield u, v, name


def climb_2d(x, y, rule, f=GRID_2D):
    """Returns the path as a list of (x, y, f, [(name, f_neighbor), ...], evaluations)."""
    path = []
    while True:
        nb = list(nbrs_2d(x, y))
        vals = [(name, int(f[u, v])) for u, v, name in nb]
        if rule == 'steepest':
            k = max(range(len(nb)), key=lambda i: (f[nb[i][0], nb[i][1]], -i))
            ev = len(nb)
            better = f[nb[k][0], nb[k][1]] > f[x, y]
        else:
            k, ev, better = None, len(nb), False
            for i, (u, v, _) in enumerate(nb):
                if f[u, v] > f[x, y]:
                    k, ev, better = i, i + 1, True
                    break
        path.append((x, y, int(f[x, y]), vals, ev, nb[k][2] if better else None))
        if not better:
            return path
        x, y = nb[k][0], nb[k][1]


def basins_2d(rule):
    end = np.zeros((G, G, 2), dtype=int)
    for x in range(G):
        for y in range(G):
            p = climb_2d(x, y, rule)
            end[x, y] = p[-1][:2]
    return end


START_2D = None   # chosen in report_2d: a start where the two rules end on different peaks


def peaks_2d():
    f = GRID_2D
    out = []
    for x in range(G):
        for y in range(G):
            if all(f[u, v] < f[x, y] for u, v, _ in nbrs_2d(x, y)):
                out.append((x, y, int(f[x, y])))
    return out


def report_2d():
    f = GRID_2D
    pk = peaks_2d()
    print('\n2-D landscape: local maxima', pk)
    # plateaus: a cell with an equal neighbor and no higher neighbor
    flat = [(x, y) for x in range(G) for y in range(G)
            if not any(f[u, v] > f[x, y] for u, v, _ in nbrs_2d(x, y))
            and (x, y, int(f[x, y])) not in pk]
    print('  cells with no higher neighbor that are not strict maxima:', flat)
    gx, gy, _ = max(pk, key=lambda t: t[2])
    for rule in ('steepest', 'first'):
        b = basins_2d(rule)
        sizes = {}
        for x in range(G):
            for y in range(G):
                k = tuple(b[x, y])
                sizes[k] = sizes.get(k, 0) + 1
        print(f'  {rule}: basin sizes', {k: v for k, v in sorted(sizes.items())},
              f' global basin {sizes[(gx, gy)]}/625 = {sizes[(gx, gy)] / 625:.3f}')
        steps = [len(climb_2d(x, y, rule)) - 1 for x in range(G) for y in range(G)]
        evals = [sum(r[4] for r in climb_2d(x, y, rule)) for x in range(G) for y in range(G)]
        print(f'    mean steps {np.mean(steps):.2f}, mean evaluations {np.mean(evals):.2f}')
    bs, bf = basins_2d('steepest'), basins_2d('first')
    diff = [(x, y) for x in range(G) for y in range(G) if tuple(bs[x, y]) != tuple(bf[x, y])]
    print(f'  starts where the two rules end on different peaks: {len(diff)}')
    return diff


def trace_2d(start):
    for rule in ('steepest', 'first'):
        p = climb_2d(*start, rule)
        print(f'  {rule} from {start}: {len(p) - 1} steps, {sum(r[4] for r in p)} evaluations')
        for x, y, v, vals, ev, chosen in p:
            nb = ', '.join(f'{n} {w}' for n, w in vals)
            print(f'    ({x:2d},{y:2d}) f={v:4d} | {nb} | evals {ev} | move {chosen}')


# ---------------------------------------------------------------- 3. kroA100 traces

def kro_traces(seed=0):
    from tsp import OPTIMA, all_deltas, apply, length, load, moves
    D = load('kroA100')
    n = len(D)
    I, J = moves(n)
    m = len(I)
    start = np.random.default_rng(seed).permutation(n)
    out = {}
    for rule in ('simple', 'steepest', 'first-choice', 'stochastic'):
        rng = np.random.default_rng(1000 + seed)
        t = list(start)
        cur, evals = length(D, t), 0
        trace = [(0, cur)]
        while True:
            dl = all_deltas(D, t, I, J)
            if rule == 'simple':
                neg = np.flatnonzero(dl < 0)
                if len(neg) == 0:
                    evals += m
                    break
                k = int(neg[0])
                evals += k + 1
            elif rule == 'first-choice':
                order = rng.permutation(m)
                neg = np.flatnonzero(dl[order] < 0)
                if len(neg) == 0:
                    evals += m
                    break
                k = int(order[neg[0]])
                evals += int(neg[0]) + 1
            elif rule == 'steepest':
                evals += m
                k = int(np.argmin(dl))
                if dl[k] >= 0:
                    break
            else:
                evals += m
                neg = np.flatnonzero(dl < 0)
                if len(neg) == 0:
                    break
                k = int(neg[rng.integers(len(neg))])
            apply(t, int(I[k]), int(J[k]))
            cur += int(dl[k])
            trace.append((evals, cur))
        trace.append((evals, cur))
        out[rule] = {'trace': trace, 'tour': list(map(int, t))}
    out['start'] = list(map(int, start))
    out['opt'] = OPTIMA['kroA100']
    return out


def report_kro():
    tr = kro_traces()
    print('\nkroA100 seed 0: start length', tr[next(iter(['simple']))]['trace'][0][1])
    for rule in ('simple', 'steepest', 'first-choice', 'stochastic'):
        t = tr[rule]['trace']
        print(f'  {rule:12s}: steps {len(t) - 2}, evaluations {t[-1][0]:,}, final {t[-1][1]}'
              f' ({100 * (t[-1][1] - tr["opt"]) / tr["opt"]:.2f}% above optimum)')
        half = next(e for e, L in t if L <= 2 * tr['opt'])
        print(f'      evaluations to reach twice the optimum: {half:,}')


# ---------------------------------------------------------------- 4. ridge

def ridge(x, y):
    return (x + y) - 10 * (x - y) ** 2


def report_ridge():
    maxima = []
    for x in range(11):
        for y in range(11):
            nb = [(x + dx, y + dy) for dx, dy, _ in MOVES if 0 <= x + dx <= 10 and 0 <= y + dy <= 10]
            if all(ridge(*p) < ridge(x, y) for p in nb):
                maxima.append((x, y))
    print('\nridge: local maxima under one-coordinate moves:', maxima)
    print('  f(k,k) =', [ridge(k, k) for k in range(11)], ' f(k+1,k) =', [ridge(k + 1, k) for k in range(10)])


def report_mutation(n=100):
    """Probability that standard bit mutation (rate 1/n) turns x into one particular string at
    Hamming distance k, and the expected number of tries until it does."""
    print(f'\n(1+1) EA mutation, n = {n}:')
    for k in (1, 2, 3):
        p = (1 / n) ** k * (1 - 1 / n) ** (n - k)
        print(f'  k = {k}: p = {p:.4g}, expected tries 1/p = {1 / p:,.0f}')
    print(f'  P(no bit flips) = {(1 - 1 / n) ** n:.4f}')


def reference_pass():
    print('\n== Reference pass (Nov 2026)')
    # 2-opt neighborhood size: pairs of non-adjacent edges, and the tours they give are distinct.
    for n, want in ((8, 20), (100, 4850)):
        pairs = [(i, j) for i in range(n) for j in range(i + 1, n)
                 if (j - i) % n not in (1, n - 1)]
        assert len(pairs) == want == n * (n - 3) // 2 == n * (n - 1) // 2 - n
    tours = set()
    for i in range(8):
        for j in range(i + 1, 8):
            if (j - i) % 8 in (1, 7):
                continue
            t = list(range(8))
            t[i + 1:j + 1] = t[i + 1:j + 1][::-1]      # remove edges (i, i+1) and (j, j+1)
            edges = frozenset(frozenset((t[k], t[(k + 1) % 8])) for k in range(8))
            tours.add(edges)
    assert len(tours) == 20
    # the move of the figure: A..H = 0..7, remove B-C and F-G, giving A B F E D C G H
    t = list(range(8))
    t[2:6] = t[2:6][::-1]
    assert ''.join('ABCDEFGH'[k] for k in t) == 'ABFEDCGH'
    print('  2-opt: 20 moves on 8 cities (20 distinct tours), 4,850 on 100')

    # Crossing edges: for segments a-b and c-d that cross at an interior point, both other
    # pairings are strictly shorter (triangle inequality through the crossing point).
    rng = np.random.default_rng(0)
    checked = 0
    while checked < 10000:
        a, b, c, d = rng.random((4, 2))
        den = (b[0] - a[0]) * (d[1] - c[1]) - (b[1] - a[1]) * (d[0] - c[0])
        if abs(den) < 1e-9:
            continue
        s = ((c[0] - a[0]) * (d[1] - c[1]) - (c[1] - a[1]) * (d[0] - c[0])) / den
        u = ((c[0] - a[0]) * (b[1] - a[1]) - (c[1] - a[1]) * (b[0] - a[0])) / den
        if not (0.01 < s < 0.99 and 0.01 < u < 0.99):
            continue
        dist = lambda p, q: float(np.hypot(*(p - q)))
        old = dist(a, b) + dist(c, d)
        assert dist(a, c) + dist(b, d) < old and dist(a, d) + dist(b, c) < old
        checked += 1
    print(f'  crossing edges: both reconnections shorter in {checked} random crossings')

    # Expected time for the walk on 0..m, turned back at 0, to reach m: e_i = m^2 - i^2.
    m = 6
    e = [m * m - i * i for i in range(m + 1)]
    assert e[m] == 0 and e[0] == 1 + e[1]
    assert all(e[i] == 1 + (e[i - 1] + e[i + 1]) / 2 for i in range(1, m))
    assert e[0] == 36
    series = sum((1 - shoulder_crossing_probability(k)) for k in range(0, 5000))
    assert abs(series - 36) < 1e-6
    assert round(shoulder_crossing_probability(), 4) == 0.9612
    print(f'  shoulder walk: expected sideways moves {e[0]} (series {series:.6f})')

    # 1-D example: starts 0..13 end at x = 8, which has no neighbor of equal height.
    f = LANDSCAPE_1D
    assert all(strict_end_1d(x)[0] == 8 for x in range(0, 14))
    assert f[7] < f[8] > f[9]
    s = sideways_success_1d()
    assert all(s[x] == 0 for x in list(range(0, 14)) + list(range(43, 61)))
    ends = [strict_end_1d(x)[0] for x in range(43, 61)]
    assert len(ends) == 18 and all(e in range(45, 51) or e == 60 for e in ends)
    # different pairs of removed edges give different tours, for several sizes
    for n in (5, 6, 9, 12):
        seen = set()
        for i in range(n):
            for j in range(i + 1, n):
                if (j - i) % n in (1, n - 1):
                    continue
                t = list(range(n))
                t[i + 1:j + 1] = t[i + 1:j + 1][::-1]
                seen.add(frozenset(frozenset((t[k], t[(k + 1) % n])) for k in range(n)))
        assert len(seen) == n * (n - 3) // 2

    # Ridge: all four one-coordinate moves from (k, k) give 2k - 9 or 2k - 11.
    for k in range(11):
        assert ridge(k, k) == 2 * k
        for dx, dy, _ in MOVES:
            x, y = k + dx, k + dy
            if 0 <= x <= 10 and 0 <= y <= 10:
                assert ridge(x, y) == (2 * k - 9 if dx + dy == 1 else 2 * k - 11)
    print('  ridge: neighbors of (k, k) are worth 2k - 9 and 2k - 11')

    # Grid: at (17, 5) first improvement reads only "up" (556 > 532) and moves there.
    row = climb_2d(17, 4, 'first')[1]
    assert row[:3] == (17, 5, 532) and row[4] == 1 and row[5] == 'up'
    assert dict(row[3])['up'] == 556 and dict(row[3])['left'] == 582

    # (1+1) EA, n = 100, one particular string two bits away.
    p2 = (1 / 100) ** 2 * (1 - 1 / 100) ** 98
    assert f'{p2:.2g}' == '3.7e-05' and round(1 / p2, -2) == 26800
    print('  all reference-pass checks passed')


if __name__ == '__main__':
    report_mutation()
    report_1d()
    diff = report_2d()
    report_ridge()
    report_kro()
    reference_pass()
