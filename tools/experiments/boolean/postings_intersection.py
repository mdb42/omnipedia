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
    EXP = experiment()
    for y, r in EXP.items():
        print(f'  y={y:>9,d}  ' + '  '.join(f'{k} {v[1]:>9,.0f} [{v[0]:,.0f}-{v[2]:,.0f}]' for k, v in r.items()))
    print('\n== Reference pass (Nov 2026)')
    import math
    from itertools import combinations

    # Merge bounds: between min(x, y) and x + y - 1 comparisons, and both are attained.
    # Every pair of lists of up to 5 docIDs drawn from 1..10 (637 lists, 405,769 merges).
    subsets = [list(c) for r in range(1, 6) for c in combinations(range(1, 11), r)]
    seen = {}
    for a in subsets:
        for b in subsets:
            n = merge_and(a, b)[1]
            assert min(len(a), len(b)) <= n <= len(a) + len(b) - 1
            lo, hi = seen.get((len(a), len(b)), (n, n))
            seen[(len(a), len(b))] = (min(lo, n), max(hi, n))
    assert len(seen) == 25 and all(v == (min(k), sum(k) - 1) for k, v in seen.items())
    print('  merge bounds min(x, y) and x + y - 1 hold, and both are attained for every pair of lengths up to 5')
    assert merge_andnot(CALPURNIA, BRUTUS) == ([54, 101], 8)

    # Galloping: a target delta entries ahead costs at most 2 ceil(log2(delta + 1)) probes (1 if delta = 0).
    L = [2 * i for i in range(5000)]
    for d in range(3000):
        for t in (2 * d, 2 * d - 1):
            if t < 0:
                continue
            n = search_and([t], L, gallop=True)[1]
            assert n <= max(1, 2 * math.ceil(math.log2(d + 1))) <= 2 * math.log2(d + 1) + 2
    # Binary (lower-bound) search over n entries: floor(log2 n) or floor(log2 n) + 1 probes.
    for n in list(range(1, 70)) + [100, 1000]:
        Ln = [2 * i for i in range(n)]
        ps = [search_and([t], Ln)[1] for t in range(-1, 2 * n + 1)]
        assert math.floor(math.log2(n)) <= min(ps) and max(ps) <= math.floor(math.log2(n)) + 1
    x, y = 100, 1_000_000
    # Probes of the long list are bounded by 2x log2(1 + y/x) + 2x. Each search that finds an entry also
    # tests it for equality with its target, at most x tests, so all docID comparisons are bounded by + 3x.
    gallop_bound = 2 * x * math.log2(1 + y / x) + 2 * x
    print(f'  galloping probes bound 2x log2(1 + y/x) + 2x = {gallop_bound:,.0f}, with tests + 3x = {gallop_bound + x:,.0f}; '
          f'2x log2(y/x) = {2 * x * math.log2(y / x):,.0f}')
    print(f'  binary estimate: x log2(y/e) = {x * math.log2(y / math.e):,.0f}')
    assert round(gallop_bound) == 2858 and round(gallop_bound + x) == 2958
    assert round(x * math.log2(y / math.e)) == 1849 and round(2 * x * math.log2(y / x)) == 2658
    with_tests = {'binary': [], 'gallop': []}
    for seed in range(30):                      # the same 30 runs as the experiment at y = 10^6
        rng = np.random.default_rng(seed)
        long = np.sort(rng.choice(10_000_000, size=y, replace=False)).tolist()
        short = np.sort(rng.choice(10_000_000, size=x, replace=False)).tolist()
        tests = sum(1 for t in short if t <= long[-1])      # searches that end on an entry to test
        g = search_and(short, long, gallop=True)[1]
        assert g <= gallop_bound and g + tests <= gallop_bound + x
        with_tests['gallop'].append(g + tests)
        with_tests['binary'].append(search_and(short, long)[1] + tests)
    med_b, med_g = EXP[y]['binary'][1], EXP[y]['gallop'][1]            # medians of the experiment itself
    med_bt, med_gt = (float(np.median(with_tests[k])) for k in ('binary', 'gallop'))
    print(f'  y = 10^6 medians: binary {med_b:,.0f} probes, {med_bt:,.0f} with tests; '
          f'galloping {med_g:,.0f} probes, {med_gt:,.0f} with tests')
    print('    exact medians:', med_b, med_g, med_bt, med_gt)
    assert [f'{v:,.0f}' for v in (med_b, med_g, med_bt, med_gt)] == ['1,860', '2,588', '1,960', '2,688']
    assert [f'{EXP[300][k][1]:.0f}' for k in ('merge', 'binary', 'gallop')] == ['398', '718', '374']
    # mean of log2 of the remaining fraction: integral of log2(1 - u) over [0, 1] is -1/ln 2
    assert abs(sum(math.log2(1 - (i + 0.5) / 10**6) for i in range(10**6)) / 10**6 + 1 / math.log(2)) < 1e-3

    # Lower bound: at least log_3 C(y, x) three-way comparisons (log_2 for two-way comparisons).
    for (sx, sy) in ((4, 8), (100, 1_000_000)):
        c = math.comb(sy, sx)
        print(f'  x={sx}, y={sy}: log3 C(y,x) = {math.log(c, 3):.2f}, log2 C(y,x) = {math.log2(c):.2f}, '
              f'x log2(y/x) = {sx * math.log2(sy / sx):.2f}, x log3(y/x) = {sx * math.log(sy / sx, 3):.2f}')
        assert math.log2(c) >= sx * math.log2(sy / sx)        # C(y, x) >= (y/x)^x
    assert math.comb(8, 4) == 70 and math.ceil(math.log(70, 3)) == 4 and math.ceil(math.log2(70)) == 7
    c = math.comb(1_000_000, 100)
    assert round(math.log(c, 3)) == 926 and round(math.log2(c)) == 1468 and round(100 * math.log(10_000, 3)) == 838
    assert round(math.log10(c)) == 442 and round(4 * math.log(2, 3), 2) == 2.52
    # measured medians (taken from the runs above, equality tests included) against the bound
    assert round(med_bt / math.log(c, 3), 1) == 2.1 and round(med_gt / math.log(c, 3), 1) == 2.9
    # the small example: 11 and 9 probes, plus one equality test for each of the 4 targets
    assert search_and(CALPURNIA, BRUTUS)[1] == 11 and search_and(CALPURNIA, BRUTUS, gallop=True)[1] == 9
    assert all(t <= BRUTUS[-1] for t in CALPURNIA) and (11 + 4, 9 + 4) == (15, 13)

    # Three lists. Caesar: the eight postings shown in IIR Figure 1.3, taken as the whole list.
    CAESAR = [1, 2, 4, 5, 6, 16, 57, 132]
    named = {'Brutus': BRUTUS, 'Caesar': CAESAR, 'Calpurnia': CALPURNIA}

    def pairwise(order):
        cur, total, steps = named[order[0]], 0, []
        for name in order[1:]:
            cur, n = merge_and(cur, named[name])
            total += n
            steps.append((list(cur), n))
        return cur, total, steps

    costs = {}
    for order in (('Calpurnia', 'Brutus', 'Caesar'), ('Calpurnia', 'Caesar', 'Brutus'), ('Brutus', 'Caesar', 'Calpurnia')):
        res, total, steps = pairwise(order)
        costs[order] = total
        print(f'  ({order[0]} AND {order[1]}) AND {order[2]}: {steps} total {total}')
        assert res == [2]
    assert costs[('Calpurnia', 'Brutus', 'Caesar')] == 8 + 7 == 15
    assert costs[('Calpurnia', 'Caesar', 'Brutus')] == 10 + 2 == 12
    assert costs[('Brutus', 'Caesar', 'Calpurnia')] == 11 + 3 == 14

    def intersect_many(lists, trace=None):
        """All lists at once: every list in turn is advanced to the first docID >= the candidate."""
        lists = sorted(lists, key=len)
        n, pos, out, calls = len(lists), [0] * len(lists), [], 0
        cand, i, agree = lists[0][0], 0, 1
        while True:
            i = (i + 1) % n
            start = pos[i]
            while pos[i] < len(lists[i]) and lists[i][pos[i]] < cand:
                pos[i] += 1
            calls += 1
            passed = lists[i][start:pos[i]]
            if pos[i] == len(lists[i]):
                if trace is not None:
                    trace.append((i, cand, passed, None, 'exhausted'))
                break
            v = lists[i][pos[i]]
            if v == cand:
                agree += 1
                if agree < n:
                    act = f'{agree} lists agree'
                else:
                    out.append(cand)
                    act = f'all agree: output {cand}'
                    pos[i] += 1
                    if pos[i] == len(lists[i]):
                        if trace is not None:
                            trace.append((i, cand, passed, v, act + '; list exhausted'))
                        break
                    cand, agree = lists[i][pos[i]], 1
                    act += f'; new candidate {cand}'
            else:
                cand, agree = v, 1
                act = f'new candidate {v}'
            if trace is not None:
                trace.append((i, cand, passed, v, act))
        return out, calls

    tr = []
    res, calls = intersect_many([BRUTUS, CAESAR, CALPURNIA], tr)
    print(f'  all three at once: {res}, {calls} advance calls')
    for row in tr:
        print('   ', row)
    assert res == [2] and calls == 8
    rng = np.random.default_rng(0)
    for _ in range(300):
        ls = [sorted(rng.choice(40, size=rng.integers(1, 20), replace=False).tolist()) for _ in range(rng.integers(2, 5))]
        want = sorted(set(ls[0]).intersection(*ls[1:]))
        assert intersect_many(ls)[0] == want
    print('  intersect_many checked against set intersection on 300 random cases')

    print('\n== Worked problems')
    # Problems 1 and 2 (adapted from Manning, Raghavan and Schuetze, Exercises 1.4 and 1.11), on new lists:
    # Cassius AND NOT Portia, and the documents Cassius OR NOT Portia leaves out.
    CASSIUS = [2, 5, 9, 16, 23, 38, 61, 140, 152]
    PORTIA = [2, 3, 9, 16, 47, 88]
    tr = []
    res, n = merge_andnot(CASSIUS, PORTIA, tr)
    print(f'  Cassius AND NOT Portia: {res} in {n} comparisons')
    for row in tr:
        print('   ', row)
    assert (res, n) == ([5, 23, 38, 61, 140, 152], 10)
    assert res == sorted(set(CASSIUS) - set(PORTIA))
    assert n <= len(CASSIUS) + len(PORTIA) - 1 == 14
    assert sorted(set(PORTIA) - set(CASSIUS)) == [3, 47, 88]           # the only documents OR NOT leaves out
    # Problem 3 (adapted from Exercise 1.5): (Antony OR Brutus) AND NOT (Calpurnia OR Cleopatra) on the six plays,
    # docIDs 1..6 in the order of the incidence matrix (bit vectors in boolean_model.py).
    P = {'Antony': [1, 2, 6], 'Brutus': [1, 2, 4], 'Calpurnia': [2], 'Cleopatra': [1]}
    left, n1 = merge_or(P['Antony'], P['Brutus'])
    right, n2 = merge_or(P['Calpurnia'], P['Cleopatra'])
    res, n3 = merge_andnot(left, right)
    print(f'  (Antony OR Brutus) {left} [{n1}], (Calpurnia OR Cleopatra) {right} [{n2}], AND NOT {res} [{n3}]')
    assert (left, n1) == ([1, 2, 4, 6], 3) and (right, n2) == ([1, 2], 1) and (res, n3) == ([4, 6], 2)
    assert sum(len(v) for v in P.values()) == 8 and n1 + n2 + n3 == 6
    assert res == sorted((set(P['Antony']) | set(P['Brutus'])) - (set(P['Calpurnia']) | set(P['Cleopatra'])))
    # Problem 4: x = 2, y = 9.
    long9 = list(range(2, 19, 2))
    assert math.comb(9, 2) == 36 and 3 ** 3 < 36 <= 3 ** 4 and round(math.log(36, 3), 2) == 3.26
    assert merge_and([16, 18], long9) == ([16, 18], 9)
    tr = []
    assert search_and([16, 18], long9, gallop=True, trace=tr) == ([16, 18], 7)
    assert tr == [(16, [2, 4, 8, 16, 12, 14], True), (18, [18], True)]
    # galloping: 7 probes plus 2 equality tests = 9 docID comparisons; with three-way probes that stop
    # at an equal docID, the probes up to and including the first equal one: 4 for 16 and 1 for 18
    assert 7 + sum(1 for t in (16, 18) if t <= long9[-1]) == 9
    assert sum(probes.index(t) + 1 for t, probes, _ in tr) == 5
    print('  x=2, y=9: bound 4, merge 9, galloping 7 probes (9 with tests; 5 with three-way probes)', tr)
    # the two extreme merges of the example on bounds
    assert merge_and([1, 2, 3, 4], list(range(5, 13)))[1] == 4
    assert merge_and([2, 4, 6, 15], [1, 3, 5, 7, 8, 9, 10, 16])[1] == 11

    print('\n== In Python (second-opinion pass, Nov 2026)')

    # The galloping code printed in the page's "In Python" section, verbatim.
    def next_geq(lst, lo, target):
        """First index k >= lo with lst[k] >= target, or len(lst) if there is none."""
        step = 1
        hi = lo
        while hi < len(lst) and lst[hi] < target:   # doubling phase
            lo = hi + 1
            hi = hi + step
            step *= 2
        hi = min(hi, len(lst))
        while lo < hi:                              # binary search in lst[lo:hi]
            mid = (lo + hi) // 2
            if lst[mid] < target:
                lo = mid + 1
            else:
                hi = mid
        return lo

    def gallop_intersect(short, long):
        answer, pos = [], 0
        for d in short:
            pos = next_geq(long, pos, d)
            if pos == len(long):
                break
            if long[pos] == d:
                answer.append(d)
                pos += 1
        return answer

    assert gallop_intersect(CALPURNIA, BRUTUS) == [2, 31]
    rng = np.random.default_rng(1)
    for _ in range(2000):
        a = sorted(rng.choice(200, size=rng.integers(0, 30), replace=False).tolist())
        b = sorted(rng.choice(200, size=rng.integers(0, 80), replace=False).tolist())
        assert gallop_intersect(a, b) == sorted(set(a) & set(b))
        assert gallop_intersect(a, b) == (search_and(a, b, gallop=True)[0] if a and b else [])
    # galloping per-target bound, including delta = 0 (one probe): max(1, 2 ceil(log2(delta + 1)))
    assert search_and([0], [2 * i for i in range(10)], gallop=True)[1] == 1
    # binary search, x = 4, y = 10^6: at most floor(log2 y) + 1 = 20 probes per search, 80 in all, 84 with tests
    assert math.floor(math.log2(10**6)) + 1 == 20
    # the medians restated in the lower-bound section
    assert [f'{v:,.0f}' for v in (EXP[10**6]['binary'][1], EXP[10**6]['gallop'][1])] == ['1,860', '2,588']
    # the crossover ratio of about 3 quoted in the opening and in "In practice": galloping beats the merge
    # at y = 300 (ratio 3) but not at y = 100
    assert EXP[300]['gallop'][1] < EXP[300]['merge'][1] and EXP[100]['gallop'][1] > EXP[100]['merge'][1]
    print('  gallop_intersect checked against set intersection on 2,000 random pairs')

    print('\n== Further numbers the page states (review pass, Dec 2026)')
    # the AND, OR and AND NOT traces of Brutus and Calpurnia: 8 comparisons each
    assert merge_and(BRUTUS, CALPURNIA) == ([2, 31], 8)
    assert merge_or(BRUTUS, CALPURNIA) == ([1, 2, 4, 11, 31, 45, 54, 101, 173, 174], 8)
    assert merge_andnot(BRUTUS, CALPURNIA) == ([1, 4, 11, 45, 173, 174], 8)
    # the medians in the page's table
    table = {100: (199, 571, 211), 1_000: (1_091, 876, 640), 10_000: (10_022, 1_202, 1_256),
             100_000: (99_429, 1_530, 1_922), 1_000_000: (994_616, 1_860, 2_588)}
    for y_, want in table.items():
        got = tuple(round(EXP[y_][k][1]) for k in ('merge', 'binary', 'gallop'))
        assert got == want, (y_, got)
    # binary search overtakes the merge between ratios 3 and 10
    assert EXP[300]['binary'][1] > EXP[300]['merge'][1] and EXP[1000]['binary'][1] < EXP[1000]['merge'][1]
    # the merge makes 0.5 to 1.1 percent fewer than x + y comparisons for y from 1,000 up
    short = {y_: 1 - EXP[y_]['merge'][1] / (100 + y_) for y_ in EXP if y_ >= 1000}
    print('  merge shortfall from x + y:', {k: round(float(v), 4) for k, v in short.items()})
    assert all(0.005 <= v <= 0.011 for v in short.values())
    # the figure caption: searches stay below 3,000; at y = x binary search costs about three times the merge
    assert all(EXP[y_][k][1] < 3000 for y_ in EXP for k in ('binary', 'gallop'))
    assert round(EXP[100]['binary'][1] / EXP[100]['merge'][1]) == 3
    # log3 C(8, 4) = 3.87
    assert round(math.log(70, 3), 2) == 3.87
    print('  all asserts passed')
