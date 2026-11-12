"""Traces and the merge-versus-search experiment for the postings-intersection article.

Run: python postings_intersection.py          (traces and the experiment table)
The figure script tools/figures/postings-intersection.py imports experiment().

Comparison counting: one three-way comparison of two docIDs counts as one.
  merge     one comparison per loop iteration
  binary    one per probe of the long list; each search covers the rest of the list
  galloping one per probe in the doubling phase plus one per probe in the binary phase
"""
import numpy as np

BRUTUS = [1, 2, 4, 11, 31, 45, 173, 174]
CALPURNIA = [2, 31, 54, 101]


def merge_and(p1, p2, trace=None):
    i = j = n = 0
    out = []
    while i < len(p1) and j < len(p2):
        n += 1
        a, b = p1[i], p2[j]
        if a == b:
            out.append(a)
            act = f'equal: output {a}, advance both'
            i += 1
            j += 1
        elif a < b:
            act = f'{a} < {b}: advance first'
            i += 1
        else:
            act = f'{a} > {b}: advance second'
            j += 1
        if trace is not None:
            trace.append((n, a, b, act))
    return out, n


def merge_or(p1, p2, trace=None):
    i = j = n = 0
    out = []
    while i < len(p1) and j < len(p2):
        n += 1
        a, b = p1[i], p2[j]
        if a == b:
            out.append(a); i += 1; j += 1; act = f'equal: output {a} once, advance both'
        elif a < b:
            out.append(a); i += 1; act = f'output {a}, advance first'
        else:
            out.append(b); j += 1; act = f'output {b}, advance second'
        if trace is not None:
            trace.append((n, a, b, act))
    rest = p1[i:] + p2[j:]
    if trace is not None and rest:
        trace.append(('', '', '', f'copy the rest: {", ".join(map(str, rest))}'))
    out += rest
    return out, n


def merge_andnot(p1, p2, trace=None):
    i = j = n = 0
    out = []
    while i < len(p1) and j < len(p2):
        n += 1
        a, b = p1[i], p2[j]
        if a == b:
            i += 1; j += 1; act = f'equal: drop {a}, advance both'
        elif a < b:
            out.append(a); i += 1; act = f'{a} < {b}: output {a}, advance first'
        else:
            j += 1; act = f'{a} > {b}: advance second'
        if trace is not None:
            trace.append((n, a, b, act))
    rest = p1[i:]
    if trace is not None and rest:
        trace.append(('', '', '', f'second list exhausted: copy {", ".join(map(str, rest))}'))
    out += rest
    return out, n


def binary_lower(a, lo, hi, x, probes):
    """First index in a[lo:hi] with a[k] >= x; appends each probed index to probes."""
    while lo < hi:
        mid = (lo + hi) // 2
        probes.append(mid)
        if a[mid] < x:
            lo = mid + 1
        else:
            hi = mid
    return lo


def search_and(short, long, gallop=False, trace=None):
    pos, n, out = 0, 0, []
    for x in short:
        if pos >= len(long):
            break
        probes = []
        if gallop:
            step, lo, hi = 1, pos, pos
            while hi < len(long):
                probes.append(hi)
                if long[hi] >= x:
                    break
                lo = hi + 1
                hi = pos + 2 * step - 1
                step *= 2
            hi = min(hi, len(long))
            k = binary_lower(long, lo, hi, x, probes)
        else:
            k = binary_lower(long, pos, len(long), x, probes)
        n += len(probes)
        hit = k < len(long) and long[k] == x
        if hit:
            out.append(x)
        if trace is not None:
            trace.append((x, [long[p] for p in probes], hit))
        pos = k + 1 if hit else k
    return out, n


def merge_count_np(a, b):
    """Iterations of the merge loop, computed without a Python loop (checked below)."""
    m = min(a[-1], b[-1])
    common = np.intersect1d(a, b, assume_unique=True).size
    return int(np.searchsorted(a, m, 'right') + np.searchsorted(b, m, 'right') - common)


def experiment(x=100, ys=(100, 300, 1_000, 3_000, 10_000, 30_000, 100_000, 300_000, 1_000_000),
               universe=10_000_000, runs=30):
    """Median and IQR of comparisons for merge, binary search and galloping, 30 seeded runs."""
    res = {}
    for y in ys:
        rows = {'merge': [], 'binary': [], 'gallop': []}
        for seed in range(runs):
            rng = np.random.default_rng(seed)
            long = np.sort(rng.choice(universe, size=y, replace=False))
            short = np.sort(rng.choice(universe, size=x, replace=False))
            ll = long.tolist()
            ss = short.tolist()
            rows['merge'].append(merge_count_np(short, long))
            rows['binary'].append(search_and(ss, ll)[1])
            rows['gallop'].append(search_and(ss, ll, gallop=True)[1])
        res[y] = {k: np.percentile(v, [25, 50, 75]) for k, v in rows.items()}
    return res


if __name__ == '__main__':
    for name, f in (('AND', merge_and), ('OR', merge_or), ('AND NOT', merge_andnot)):
        tr = []
        out, n = f(BRUTUS, CALPURNIA, tr)
        print(f'== Brutus {name} Calpurnia: {out} in {n} comparisons')
        for row in tr:
            print('  ', row)
    out, n = merge_andnot(CALPURNIA, BRUTUS)
    print(f'== Calpurnia AND NOT Brutus (operands swapped): {out} in {n} comparisons')
    print(f'== merge comparison bounds for lengths {len(CALPURNIA)} and {len(BRUTUS)}: '
          f'at least {min(len(CALPURNIA), len(BRUTUS))}, at most {len(CALPURNIA) + len(BRUTUS) - 1}')
    for g in (False, True):
        tr = []
        out, n = search_and(CALPURNIA, BRUTUS, gallop=g, trace=tr)
        print(f'== {"galloping" if g else "binary"} search of Calpurnia into Brutus: {out}, {n} probes')
        for row in tr:
            print('  ', row)
    # check the vectorized merge count against the loop
    rng = np.random.default_rng(0)
    for _ in range(200):
        a = np.sort(rng.choice(60, size=rng.integers(1, 30), replace=False))
        b = np.sort(rng.choice(60, size=rng.integers(1, 30), replace=False))
        assert merge_count_np(a, b) == merge_and(a.tolist(), b.tolist())[1]
        assert search_and(a.tolist(), b.tolist())[0] == merge_and(a.tolist(), b.tolist())[0]
        assert search_and(a.tolist(), b.tolist(), True)[0] == merge_and(a.tolist(), b.tolist())[0]
    print('vectorized merge count and search results checked on 200 random pairs')
    print('== experiment: x = 100, universe 10^7, 30 seeds; median [IQR]')
    for y, r in experiment().items():
        print(f'  y={y:>9,d}  ' + '  '.join(f'{k} {v[1]:>9,.0f} [{v[0]:,.0f}-{v[2]:,.0f}]' for k, v in r.items()))
