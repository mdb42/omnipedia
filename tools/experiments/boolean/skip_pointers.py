"""Skip-pointer intersection (Manning, Raghavan, and Schuetze 2008, Figure 2.10) with
operation counts, the article's traced example, and the skip-spacing experiment.

Run: python skip_pointers.py
The figure script tools/figures/skip-pointers.py imports from here.

Counting: a docID comparison is one iteration of the main loop (one three-way
comparison of the docIDs at the two pointers). A skip check is one evaluation of
"the list has a skip here and the skip target's docID <= the other docID";
positions without a skip pointer cost no check.
"""
import math

import numpy as np


def skips_for(n, s):
    """Skip pointers every s entries: index k -> k + s, for k = 0, s, 2s, ... while k + s < n."""
    if s is None or s <= 0:
        return {}
    return {k: k + s for k in range(0, n, s) if k + s < n}


def intersect_with_skips(p1, p2, s1=None, s2=None, trace=None):
    """Returns (answer, docID comparisons, skip checks, skips followed)."""
    sk1, sk2 = skips_for(len(p1), s1), skips_for(len(p2), s2)
    i = j = 0
    comps = checks = followed = 0
    out = []

    def try_skip(lst, sk, k, target):
        nonlocal checks, followed
        if k not in sk:
            return k, False
        checks += 1
        if lst[sk[k]] > target:
            return k, False
        while True:                       # follow, then keep following while allowed
            k = sk[k]
            followed += 1
            if trace is not None:
                trace.append(('skip', lst[k]))
            if k not in sk:
                return k, True
            checks += 1
            if lst[sk[k]] > target:
                return k, True

    while i < len(p1) and j < len(p2):
        comps += 1
        a, b = p1[i], p2[j]
        if trace is not None:
            trace.append(('cmp', a, b))
        if a == b:
            out.append(a)
            i += 1
            j += 1
        elif a < b:
            i, moved = try_skip(p1, sk1, i, b)
            if not moved:
                i += 1
        else:
            j, moved = try_skip(p2, sk2, j, a)
            if not moved:
                j += 1
    return out, comps, checks, followed


def spacing_experiment(L=10_000, xs=(1, 10, 100), spacings=None, universe=1_000_000, runs=30):
    """Median and IQR of (docID comparisons + skip checks) against skip spacing."""
    if spacings is None:
        spacings = sorted({int(round(v)) for v in np.logspace(0, math.log10(L / 2), 40)})
    res = {}
    for x in xs:
        res[x] = {}
        for s in spacings:
            costs = []
            for seed in range(runs):
                rng = np.random.default_rng(seed)
                long = np.sort(rng.choice(universe, size=L, replace=False)).tolist()
                short = np.sort(rng.choice(universe, size=x, replace=False)).tolist()
                _, c, k, _ = intersect_with_skips(short, long, None, s)
                costs.append(c + k)
            res[x][s] = np.percentile(costs, [25, 50, 75])
    return res


if __name__ == '__main__':
    long = list(range(3, 148, 3))
    short = [40, 41, 90, 141]
    print('long list length', len(long), 'skips', {long[a]: long[b] for a, b in skips_for(len(long), 7).items()})
    tr = []
    out, c, k, f = intersect_with_skips(long, short, 7, None, tr)
    print('with skips every 7:', out, 'docID comparisons', c, 'skip checks', k, 'followed', f, 'total', c + k)
    print('  trace:', ' '.join(f'{t[1]}:{t[2]}' if t[0] == 'cmp' else f'->{t[1]}' for t in tr))
    out0, c0, _, _ = intersect_with_skips(long, short)
    print('plain merge:', out0, 'comparisons', c0)
    for s in (1, 2, 3, 5, 7, 10, 14, 24):
        o, c, k, f = intersect_with_skips(long, short, s, None)
        print(f'  spacing {s:2d}: comparisons {c:2d}, checks {k:2d}, followed {f:2d}, total {c + k:2d}')

    print('== spacing experiment, L = 10,000, universe 10^6, 30 seeds; median cost')
    # same grid as the figure (tools/figures/skip-pointers.py): log-spaced plus the model optima
    grid = sorted({int(round(v)) for v in np.logspace(0, math.log10(10_000 / 2), 40)} | {10, 32, 100})
    res = spacing_experiment(spacings=grid)
    for x, row in res.items():
        best = min(row, key=lambda s: row[s][1])
        print(f'  x={x:3d}: best spacing {best} (median {row[best][1]:.0f}), '
              f'sqrt(L)=100 -> {row.get(100, [0, float("nan")])[1]:.0f}, '
              f'no skips -> merge; model optimum sqrt(L/x) = {math.sqrt(10_000 / x):.0f}, 2 sqrt(Lx) = {2 * math.sqrt(10_000 * x):.0f}')
    # the minima are shallow: medians at spacings near them
    near = spacing_experiment(xs=(1, 10), spacings=[30, 32, 63, 71, 80, 90, 100, 110])
    for x, row in near.items():
        print(f'  x={x:3d} near the minimum: ' + ', '.join(f's={s}: {v[1]:.0f}' for s, v in row.items()))
    # plain merge cost, same seeds
    plain = {}
    for x in (1, 10, 100):
        cs = []
        for seed in range(30):
            rng = np.random.default_rng(seed)
            lg = np.sort(rng.choice(1_000_000, size=10_000, replace=False)).tolist()
            sh = np.sort(rng.choice(1_000_000, size=x, replace=False)).tolist()
            cs.append(intersect_with_skips(sh, lg)[1])
        plain[x] = (np.median(cs), np.percentile(cs, 25), np.percentile(cs, 75))
        print(f'  x={x:3d}: plain merge median {np.median(cs):.0f} [IQR {np.percentile(cs, 25):.0f}-{np.percentile(cs, 75):.0f}]')
    print('\n== Reference pass (Nov 2026)')
    # numbers already in the article, pinned
    assert intersect_with_skips(long, short, 7, None) == ([90, 141], 24, 8, 4)
    assert intersect_with_skips(long, short)[1] == 49
    o, c, k, f = intersect_with_skips(long, short, 1, None)
    assert (c, k, f, c + k) == (8, 48, 44, 56)
    o, c, k, f = intersect_with_skips(long, short, 4, None)
    assert c + k == 31
    # "Best spacing" in the article's table is the best of the spacings swept (the figure's grid).
    best = {x: min(row, key=lambda s: row[s][1]) for x, row in res.items()}
    assert best == {1: 100, 10: 32, 100: 11} and len(grid) == 40
    assert [round(res[x][best[x]][1]) for x in (1, 10, 100)] == [92, 613, 2202]
    # spacings outside the sweep can do slightly better: the minima are shallow
    assert (round(near[1][110][1]), round(near[1][100][1])) == (87, 92)
    assert (round(near[10][30][1]), round(near[10][32][1])) == (610, 613)
    wide = [round(v[1]) for s, v in near[1].items() if 63 <= s <= 110]
    assert len(wide) == 6 and min(wide) == 87 and max(wide) == 96
    # a start at offset r from the skip position before it: back r, forward (s - r) mod s; both average (s - 1)/2
    for s in (4, 7, 100):
        assert sum(range(s)) / s == (s - 1) / 2 == sum((s - r) % s for r in range(s)) / s

    print('\n== Revision checks (Dec 2026)')
    # inputs: the 49 multiples of 3 up to 147; L = 10,000 and 30 runs in the experiment
    assert long[-1] == 147 and len(long) == 49
    assert spacing_experiment.__defaults__[0] == 10_000 and spacing_experiment.__defaults__[4] == 30
    # the spacing-7 skip map, and five single steps from 93 to 108
    assert {long[a]: long[b] for a, b in skips_for(len(long), 7).items()} == {3: 24, 24: 45, 45: 66, 66: 87, 87: 108, 108: 129}
    assert [t[1] for t in tr if t[0] == 'cmp' and t[2] == 141 and 93 <= t[1] < 108] == [93, 96, 99, 102, 105]
    # the spacing table: (skip pointers, docID comparisons, skip checks, skips followed, total)
    table = {2: (24, 10, 26, 21, 36), 3: (16, 13, 19, 13, 32), 5: (9, 17, 11, 7, 28), 7: (6, 24, 8, 4, 32),
             10: (4, 31, 5, 2, 36), 14: (3, 36, 4, 1, 40), 24: (2, 49, 2, 0, 51)}
    for s, row in table.items():
        o, c, k, f = intersect_with_skips(long, short, s, None)
        assert (len(skips_for(len(long), s)), c, k, f, c + k) == row, s
    totals = {s: sum(intersect_with_skips(long, short, s, None)[1:3]) for s in range(1, 25)}
    assert min(totals, key=totals.get) == 5 and totals[5] == 28 and sorted(totals.values())[1] == 31 == totals[4]
    # Brutus and Calpurnia, at the spacings the demo offers: no spacing beats the plain merge's 8
    B, Cal = [1, 2, 4, 11, 31, 45, 173, 174], [2, 31, 54, 101]
    assert intersect_with_skips(B, Cal)[1] == 8
    assert {s: sum(intersect_with_skips(B, Cal, s, None)[1:3]) for s in (2, 3, 5, 7)} == {2: 10, 3: 10, 5: 9, 7: 9}
    assert skips_for(8, 10) == skips_for(8, 14) == {}
    # medians at s = 100, the ratio "about three times", and the plain merge
    assert (round(res[10][100][1]), round(res[100][100][1])) == (1026, 6502)
    assert 2.5 < res[100][100][1] / res[100][best[100]][1] < 3.5 and round(6502 / 2202, 2) == 2.95
    assert [round(plain[x][0]) for x in (1, 10, 100)] == [4387, 9105, 10017]
    assert (round(plain[1][1]), round(plain[1][2])) == (1497, 5992)

    print('\n== Worked problems')
    # Problem 2: adapted from Manning, Raghavan and Schuetze (2008), Exercise 2.6, with new numbers.
    ex = [2, 5, 9, 13, 17, 21, 25, 29, 33, 38, 52, 64, 95, 101, 133, 170]
    assert len(ex) == 16 and math.isqrt(16) == 4
    tr = []
    out, c0, _, _ = intersect_with_skips(ex, [52], None, None, tr)
    print('  plain merge:', out, c0, 'comparisons;', ' '.join(str(t[1]) for t in tr))
    assert (out, c0) == ([52], 11)
    assert len(ex) - (ex.index(52) + 1) == 5              # five postings after 52 never read
    print('  skips:', {ex[a]: ex[b] for a, b in skips_for(16, 4).items()})
    assert {ex[a]: ex[b] for a, b in skips_for(16, 4).items()} == {2: 17, 17: 33, 33: 95}
    tr = []
    out, c, k, f = intersect_with_skips(ex, [52], 4, None, tr)
    print('  with skips every 4:', out, 'docID comparisons', c, 'skip checks', k, 'followed', f)
    print('   ', ' '.join(f'{t[1]}:{t[2]}' if t[0] == 'cmp' else f'->{t[1]}' for t in tr))
    assert (out, c, k, f) == ([52], 4, 4, 2)
    compared = [t[1] for t in tr if t[0] == 'cmp']
    assert compared == [2, 33, 38, 52]
    # passed over by the two skips followed; distinct docIDs compared with 52 (comparisons and skip targets)
    assert set(ex[:ex.index(33)]) - set(compared) - {17} == {5, 9, 13, 21, 25, 29}
    assert len(set(compared) | {17, 33, 95}) == 6
    # Problem 3: the model for L = 1,000,000 and x = 100.
    L, x = 1_000_000, 100
    cost = lambda s: L / s + x * s
    assert math.sqrt(L / x) == 100 and cost(100) == 20_000 == 2 * math.sqrt(L * x)
    assert math.sqrt(L) == 1000 and cost(1000) == 101_000
    assert all(cost(s) >= cost(100) for s in range(1, 5001))
    print('  L = 10^6, x = 100: best spacing 100, cost 20,000; at spacing 1,000 the model gives 101,000')
