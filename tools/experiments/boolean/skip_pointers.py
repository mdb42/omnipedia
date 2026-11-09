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
    for x in (1, 10, 100):
        cs = []
        for seed in range(30):
            rng = np.random.default_rng(seed)
            lg = np.sort(rng.choice(1_000_000, size=10_000, replace=False)).tolist()
            sh = np.sort(rng.choice(1_000_000, size=x, replace=False)).tolist()
            cs.append(intersect_with_skips(sh, lg)[1])
        print(f'  x={x:3d}: plain merge median {np.median(cs):.0f} [IQR {np.percentile(cs, 25):.0f}-{np.percentile(cs, 75):.0f}]')
