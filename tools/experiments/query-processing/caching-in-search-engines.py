"""Numbers for /library/caching-in-search-engines.

Run from this directory with either Python (system 3.13 or the repository's .venv 3.11); needs
NumPy only:

    python caching-in-search-engines.py

The site stores no query log, by policy, so every stream here is SYNTHETIC: requests drawn
independently from a Zipf-like law over U distinct queries (the independent reference model).
Random numbers come from numpy.random.default_rng(seed).random(), turned into query ranks by
inverse-CDF lookup, so the streams do not depend on the NumPy version. Seeds 1..30; medians and
quartiles are computed exactly (integer hit counts, linear interpolation as numpy.percentile).

Sections
 1. the model: exact hit rates of a static cache (generalized harmonic numbers), the integral
    bounds of the page, the infinite-cache repeat rate, LRU with one entry, the Che approximation
 2. simulation, U = 100,000 queries, s in {0.8, 1.0, 1.2}, C in {100, 1,000, 10,000}:
    ideal static cache, static cache filled from a training log, LRU, and a half static, half LRU
    cache, against the formulas
 3. drifting popularity: the same policies when popular queries change
 4. time to live: hit rate and stale share against the derived formulas
 5. a postings cache as a knapsack (small exact example)
 6. worked problems
 7. checks added later (appended): the Yahoo! log's share of distinct queries, simulation against
    formula within 0.001, per-seed comparisons and paired t-tests over the 30 seeds (computed here,
    no SciPy), and the quartiles of the drift table

Every number the page shows is asserted here, and chk() also asserts that the string appears on
the page.
"""
import math
import os
from collections import OrderedDict
from fractions import Fraction as Fr

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
PAGE = os.path.join(ROOT, 'app', 'content', 'library', 'caching-in-search-engines.md')
page = open(PAGE, encoding='utf-8').read() if os.path.exists(PAGE) else ''
missing = []
SEEDS = range(1, 31)
SIM_ROWS = {}
DRIFT_RES = {}
SIM_RES = {}
CHE_OUT = {}     # per-seed hit rates, kept for the per-seed checks at the end (no output of their own)
DRIFT_ROWS = {}


def half_up(x, places):
    x = Fr(x)
    q = 10 ** places
    v = math.floor(x * q + Fr(1, 2))
    s = f'{v // q:,}'
    return s + ('.' + str(v % q).zfill(places) if places else '')


def chk(value, shown):
    """Assert that value, rounded half up as the page rounds it, is the string shown, and note
    whether the page shows it. Floats are converted exactly (Fraction(float))."""
    places = len(shown.split('.')[1]) if '.' in shown else 0
    got = half_up(Fr(value), places)
    if os.environ.get('EQP_DISCOVER') and got != shown:
        print(f'      !! chk: got {got}, page says {shown}')
        return
    assert got == shown, (got, shown)
    if shown not in page:
        missing.append(shown)


def median_iqr(xs):
    c = sorted(Fr(x) for x in xs)

    def quant(q):
        pos = Fr(len(c) - 1) * q
        lo = math.floor(pos)
        hi = min(lo + 1, len(c) - 1)
        return c[lo] + (pos - lo) * (c[hi] - c[lo])
    return quant(Fr(1, 2)), quant(Fr(1, 4)), quant(Fr(3, 4))


def fmt(m):
    return f'{float(m[0]):.4f} [{float(m[1]):.4f}, {float(m[2]):.4f}]'


# ---------------------------------------------------------------------------- the model
def weights(U, s):
    return [i ** -s for i in range(1, U + 1)]


def H(n, s):
    """Generalized harmonic number H_{n,s} = sum_{i<=n} i^-s."""
    return math.fsum(i ** -s for i in range(1, n + 1))


def probs(U, s):
    w = weights(U, s)
    z = math.fsum(w)
    return [x / z for x in w]


def static_hit(U, s, C):
    return H(C, s) / H(U, s)


def che(p, C):
    """Che approximation (as stated by Fricker, Robert and Roberts 2012, eqs. 1 and 2): the root
    t of sum_i (1 - exp(-p_i t)) = C, and the hit rate sum_i p_i (1 - exp(-p_i t))."""
    lo, hi = 0.0, 1.0
    f = lambda t: math.fsum(1 - math.exp(-x * t) for x in p)
    while f(hi) < C:
        hi *= 2
    for _ in range(100):
        mid = (lo + hi) / 2
        if f(mid) < C:
            lo = mid
        else:
            hi = mid
    t = (lo + hi) / 2
    return t, math.fsum(x * (1 - math.exp(-x * t)) for x in p)


def model():
    print('1. The model')
    U = 100000
    for s in (0.8, 1.0, 1.2):
        print(f'   s = {s}: H_U,s = {H(U, s):.4f}; share of the top query {1 / H(U, s):.4f}')
    # ---- s = 1: harmonic numbers and the integral bounds ln(n+1) <= H_n <= 1 + ln n
    for n in (1, 10, 100, 1000, 10000, 100000):
        assert math.log(n + 1) <= H(n, 1) <= 1 + math.log(n)
    chk(H(1000, 1), '7.4855')
    chk(H(U, 1), '12.0901')
    chk(static_hit(U, 1, 1000), '0.619')
    chk(math.log(1000) / math.log(U), '0.600')
    chk(math.log(1001) / (1 + math.log(U)), '0.552')
    chk((1 + math.log(1000)) / math.log(U + 1), '0.687')
    chk(static_hit(U, 1, 100), '0.429')
    chk(static_hit(U, 1, 10000), '0.810')
    chk(1 / H(U, 1), '0.083')
    # each tenfold step adds about ln 10 / H_U
    chk(math.log(10) / H(U, 1), '0.190')
    chk(static_hit(U, 1, 10000) - static_hit(U, 1, 1000), '0.190')
    chk(static_hit(U, 1, 1000) - static_hit(U, 1, 100), '0.190')
    # ---- s < 1: bounds from integrals; ratio close to (C/U)^(1-s)
    s = 0.8
    for n in (100, 1000, 10000, 100000):
        lo = ((n + 1) ** (1 - s) - 1) / (1 - s)
        hi = 1 + (n ** (1 - s) - 1) / (1 - s)
        assert lo <= H(n, s) <= hi
    chk(static_hit(U, 0.8, 100), '0.179')
    chk(static_hit(U, 0.8, 1000), '0.340')
    chk(static_hit(U, 0.8, 10000), '0.595')
    chk((1000 / U) ** 0.2, '0.398')
    chk((10000 / U) ** 0.2, '0.631')
    chk((100 / U) ** 0.2, '0.251')
    # ---- s > 1: the tail
    s = 1.2
    for C in (100, 1000, 10000):
        tail = H(U, s) - H(C, s)
        lo = ((C + 1) ** (1 - s) - (U + 1) ** (1 - s)) / (s - 1)
        hi = (C ** (1 - s) - U ** (1 - s)) / (s - 1)
        assert lo <= tail <= hi
    chk(static_hit(U, 1.2, 100), '0.708')
    chk(static_hit(U, 1.2, 1000), '0.852')
    chk(static_hit(U, 1.2, 10000), '0.943')
    chk(H(U, 1.2), '5.092')
    # ---- infinite cache, finite stream (Breslau et al. 1999, eq. 1) and the share of repeats
    p = probs(U, 1.0)
    for R, shown in ((1000, '0.461'), (10000, '0.650'), (100000, '0.835'), (1000000, '0.976')):
        nxt = math.fsum(x * (1 - (1 - x) ** R) for x in p)
        chk(nxt, shown)
    for R, shown in ((100000, '0.756'),):
        distinct = math.fsum(1 - (1 - x) ** R for x in p)
        chk(1 - distinct / R, shown)
    chk(math.fsum(1 - (1 - x) ** 100000 for x in p), '24,449')
    chk(math.fsum(100000 * x * (1 - x) ** 99999 for x in p), '16,511')   # expected queries seen exactly once
    # ---- LRU with one entry: hit rate = sum p_i^2; uniform popularity: C/U, and Che agrees exactly
    for s, shown in ((0.8, '0.0011'), (1.0, '0.0113'), (1.2, '0.0534')):
        pp = probs(U, s)
        chk(math.fsum(x * x for x in pp), shown)
    uni = [1 / 1000] * 1000
    for C in (1, 10, 500, 999):
        t, h = che(uni, C)
        assert abs(h - C / 1000) < 1e-12
    chk(math.fsum(x * x for x in probs(3, 1.0)), '0.405')
    # ---- Che approximation for the simulated settings
    out = {}
    for s in (0.8, 1.0, 1.2):
        pp = probs(U, s)
        for C in (100, 1000, 10000):
            t, h = che(pp, C)
            out[(s, C)] = (t, h)
            print(f'   Che: s = {s}, C = {C:6d}: characteristic time {t:12.1f} requests, hit rate {h:.4f}; '
                  f'static {static_hit(U, s, C):.4f}')
            assert h < static_hit(U, s, C)
    return out


# ---------------------------------------------------------------------------- simulation
def stream(seed, cdf, R):
    u = np.random.default_rng(seed).random(R)
    return np.searchsorted(cdf, u, side='right')          # 0-based popularity rank of each request


def lru_hits(reqs, C, start, static=None):
    """Hits among reqs[start:] of an LRU cache of C entries (requests before start warm it up).
    static: a set of queries held permanently in a separate static part (hits there are counted
    and do not touch the LRU part)."""
    od = OrderedDict()
    hits = 0
    static = static or ()
    for pos, q in enumerate(reqs):
        if q in static:
            if pos >= start:
                hits += 1
            continue
        if q in od:
            od.move_to_end(q)
            if pos >= start:
                hits += 1
        elif C > 0:
            od[q] = None
            if len(od) > C:
                od.popitem(last=False)
    return hits


def top_trained(train, C):
    """The C most frequent queries of a training log; ties by smaller id."""
    ids, counts = np.unique(train, return_counts=True)
    order = np.lexsort((ids, -counts))
    return set(ids[order[:C]].tolist())


def review_checks():
    """Checks added after the independent review."""
    print('\n1b. Shares of distinct queries from the counts of Fagni et al. (2006), Table I')
    for name, req, dist, shown, rep in (('Excite', 2475684, 1598908, '65', '35'), ('Tiscali', 3278211, 1538934, '47', '53'),
                                        ('Alta Vista', 7175648, 2657410, '37', '63')):
        share = Fr(dist, req)
        print(f'   {name}: {float(share):.4f} distinct, {float(1 - share):.4f} repeats')
        assert half_up(100 * share, 0) == shown and half_up(100 * (1 - share), 0) == rep
        for needle in (f'| {shown}% |', f'{rep} percent'):
            if needle not in page:
                missing.append(needle)
    # Theorem 1 needs the policy's random choices to be independent of the WHOLE stream: two equally
    # likely queries, Z = X1 xor X2 is independent of X2 (and of later requests), yet (X1, Z) gives X2.
    joint = {}
    for x1 in (0, 1):
        for x2 in (0, 1):
            joint[(x1, x2, x1 ^ x2)] = Fr(1, 4)
    for z in (0, 1):
        for x2 in (0, 1):
            pz = sum(v for (a, b, c), v in joint.items() if c == z)
            px = sum(v for (a, b, c), v in joint.items() if b == x2)
            pzx = sum(v for (a, b, c), v in joint.items() if c == z and b == x2)
            assert pzx == pz * px                                # Z independent of X2
    hit = sum(v for (x1, x2, z), v in joint.items() if (x1 ^ z) == x2)
    assert hit == 1 and Fr(1, 2) == Fr(1, 2)                     # the cache loading X1 xor Z always hits
    print('   counterexample to a weaker hypothesis of Theorem 1: hit probability', hit, 'against static 1/2')
    # distinct queries in a log of 100,000 requests, s = 0.8 and s = 1
    for sexp, lo, hi in ((0.8, 39500, 40500), (1.0, 24000, 24900)):
        pp = probs(100000, sexp)
        dq = math.fsum(1 - (1 - x) ** 100000 for x in pp)
        print(f'   s = {sexp}: {dq:.0f} distinct queries expected in 100,000 requests')
        assert lo < dq < hi


def simulate(che_out):
    print('\n2. Simulation: U = 100,000 queries, 100,000 training requests then 300,000 measured, seeds 1..30')
    U, WARM, R = 100000, 100000, 300000
    res = {}
    for s in (0.8, 1.0, 1.2):
        w = np.array(weights(U, s))
        cdf = np.cumsum(w / w.sum())
        cdf[-1] = 1.0
        rows = {(C, pol): [] for C in (100, 1000, 10000) for pol in ('ideal', 'trained', 'lru', 'sdc')}
        for seed in SEEDS:
            reqs = stream(seed, cdf, WARM + R)
            train, test = reqs[:WARM], reqs[WARM:]
            lst = reqs.tolist()
            for C in (100, 1000, 10000):
                rows[(C, 'ideal')].append(Fr(int((test < C).sum()), R))
                tr = top_trained(train, C)
                rows[(C, 'trained')].append(Fr(int(np.isin(test, np.fromiter(tr, dtype=np.int64)).sum()), R))
                rows[(C, 'lru')].append(Fr(lru_hits(lst, C, WARM), R))
                half = top_trained(train, C // 2)
                rows[(C, 'sdc')].append(Fr(lru_hits(lst, C - C // 2, WARM, static=half), R))
        SIM_ROWS[s] = rows
        for C in (100, 1000, 10000):
            ex = static_hit(U, s, C)
            ch = che_out[(s, C)][1]
            m = {pol: median_iqr(rows[(C, pol)]) for pol in ('ideal', 'trained', 'lru', 'sdc')}
            res[(s, C)] = m
            print(f'   s = {s}, C = {C:6d}: static formula {ex:.4f}, ideal static {fmt(m["ideal"])}; '
                  f'Che {ch:.4f}, LRU {fmt(m["lru"])}; trained static {fmt(m["trained"])}; half and half {fmt(m["sdc"])}')
            # the simulation agrees with the formulas
            assert abs(float(m['ideal'][0]) - ex) < 0.003
            assert abs(float(m['lru'][0]) - ch) < 0.004
            # the ordering proved on the page: no policy beats the ideal static cache in expectation
            assert m['ideal'][0] > m['lru'][0] and m['ideal'][0] > m['sdc'][0] and m['ideal'][0] >= m['trained'][0]
    return res


def assert_sim(res, che_out):
    U = 100000
    SIM_RES.update(res)
    CHE_OUT.update(che_out)
    shown = {
        (0.8, 100): ('0.179', '0.179', '0.068', '0.068', '0.178'),
        (0.8, 1000): ('0.340', '0.340', '0.204', '0.204', '0.334'),
        (0.8, 10000): ('0.595', '0.595', '0.469', '0.469', '0.566'),
        (1.0, 100): ('0.429', '0.429', '0.290', '0.290', '0.429'),
        (1.0, 1000): ('0.619', '0.619', '0.506', '0.506', '0.615'),
        (1.0, 10000): ('0.810', '0.810', '0.737', '0.737', '0.791'),
        (1.2, 100): ('0.708', '0.708', '0.606', '0.606', '0.707'),
        (1.2, 1000): ('0.852', '0.851', '0.795', '0.795', '0.848'),
        (1.2, 10000): ('0.943', '0.943', '0.918', '0.917', '0.922'),
    }
    for (s, C), (form, ideal, ch, lru, trained) in shown.items():
        chk(static_hit(U, s, C), form)
        chk(res[(s, C)]['ideal'][0], ideal)
        chk(che_out[(s, C)][1], ch)
        chk(res[(s, C)]['lru'][0], lru)
        chk(res[(s, C)]['trained'][0], trained)
    for (s, C), sdc in (((0.8, 1000), '0.294'), ((1.0, 1000), '0.575'), ((1.2, 1000), '0.826'), ((1.2, 10000), '0.927')):
        chk(res[(s, C)]['sdc'][0], sdc)
    # widest interquartile range of any cell
    widest = max(v[2] - v[1] for m in res.values() for v in m.values())
    print(f'   widest interquartile range of any cell: {float(widest):.4f}')
    chk(widest, '0.002')
    gaps = [res[k]['ideal'][0] - res[k]['lru'][0] for k in res]
    chk(sum(gaps) / len(gaps), '0.10')
    chk(max(gaps), '0.139')
    assert max(gaps) == res[(1.0, 100)]['ideal'][0] - res[(1.0, 100)]['lru'][0]
    rel = {k: res[k]['lru'][0] / res[k]['ideal'][0] for k in res}
    assert min(rel, key=rel.get) == (0.8, 100)
    chk(che_out[(1.0, 1000)][0], '1,735.5')
    chk(res[(0.8, 10000)]['ideal'][0] - res[(0.8, 10000)]['trained'][0], '0.03')


# ---------------------------------------------------------------------------- drift
def drift():
    print('\n3. Drifting popularity: U = 100,000, s = 1, C = 1,000; every 10,000 requests, m of the 1,000')
    print('   most popular ranks are handed to queries drawn at random from all U; 100,000 + 300,000 requests')
    U, WARM, R, C, EPOCH = 100000, 100000, 300000, 1000, 10000
    w = np.array(weights(U, 1.0))
    cdf = np.cumsum(w / w.sum())
    cdf[-1] = 1.0
    res = {}
    for m in (0, 5, 20, 50):
        rows = {'trained': [], 'lru': [], 'sdc': []}
        for seed in SEEDS:
            ranks = stream(seed, cdf, WARM + R)
            rng = np.random.default_rng(1000 + seed)
            perm = np.arange(U)                                # rank -> query id
            ids = np.empty(WARM + R, dtype=np.int64)
            for e in range((WARM + R) // EPOCH):
                lo, hi = e * EPOCH, (e + 1) * EPOCH
                if e * EPOCH >= WARM and m:
                    a = np.floor(rng.random(m) * 1000).astype(np.int64)     # ranks among the top 1,000
                    b = np.floor(rng.random(m) * U).astype(np.int64)        # any rank
                    for x, y in zip(a.tolist(), b.tolist()):
                        perm[x], perm[y] = perm[y], perm[x]
                ids[lo:hi] = perm[ranks[lo:hi]]
            train, test = ids[:WARM], ids[WARM:]
            lst = ids.tolist()
            tr = top_trained(train, C)
            rows['trained'].append(Fr(int(np.isin(test, np.fromiter(tr, dtype=np.int64)).sum()), R))
            rows['lru'].append(Fr(lru_hits(lst, C, WARM), R))
            rows['sdc'].append(Fr(lru_hits(lst, C // 2, WARM, static=top_trained(train, C // 2)), R))
        DRIFT_ROWS[m] = rows
        res[m] = {k: median_iqr(v) for k, v in rows.items()}
        print(f'   m = {m:2d}: trained static {fmt(res[m]["trained"])}; LRU {fmt(res[m]["lru"])}; '
              f'half and half {fmt(res[m]["sdc"])}')
    for m, tr, lru, sdc in ((0, '0.615', '0.506', '0.575'), (5, '0.578', '0.506', '0.567'), (20, '0.461', '0.506', '0.545'),
                            (50, '0.319', '0.505', '0.514')):
        chk(res[m]['trained'][0], tr)
        chk(res[m]['lru'][0], lru)
        chk(res[m]['sdc'][0], sdc)
    DRIFT_RES.update(res)
    return res


# ---------------------------------------------------------------------------- time to live
def ttl():
    print('\n4. Time to live: unlimited cache, entries expire tau after they were computed; Poisson arrivals,')
    print('   one request per unit of time in total; U = 100,000, s = 1; 500,000 requests, seeds 1..30.')
    print('   Counted: the requests that arrive after time 100,000.')
    U, R, T0 = 100000, 500000, 100000.0
    p = probs(U, 1.0)
    w = np.array(weights(U, 1.0))
    cdf = np.cumsum(w / w.sum())
    cdf[-1] = 1.0
    res = {}
    MU = 1 / 20000                                         # rate at which a query's true results change
    for tau in (1000, 10000, 30000):
        hits, stale = [], []
        for seed in SEEDS:
            rng = np.random.default_rng(seed)
            q = np.searchsorted(cdf, rng.random(R), side='right').tolist()
            t = np.cumsum(-np.log1p(-rng.random(R))).tolist()            # arrival times, rate 1
            chg = (-np.log1p(-rng.random(R)) / MU).tolist()              # time until the cached answer goes stale
            born, bad = {}, {}
            h = st = n = 0
            for i in range(R):
                qi, ti = q[i], t[i]
                b = born.get(qi)
                count = ti > T0
                n += count
                if b is not None and ti - b <= tau:
                    if count:
                        h += 1
                        if ti >= bad[qi]:
                            st += 1
                else:
                    born[qi] = ti
                    bad[qi] = ti + chg[i]
            hits.append(Fr(h, n))
            stale.append(Fr(st, h))
        form = math.fsum(x * (x * tau) / (1 + x * tau) for x in p)
        sform = 1 - (1 - math.exp(-MU * tau)) / (MU * tau)
        res[tau] = (median_iqr(hits), form, median_iqr(stale), sform)
        print(f'   tau = {tau:6d}: hit rate {fmt(res[tau][0])}, formula {form:.4f}; stale share of hits '
              f'{fmt(res[tau][2])}, formula {sform:.4f}')
        assert abs(float(res[tau][0][0]) - form) < 0.003 and abs(float(res[tau][2][0]) - sform) < 0.01
    for tau, h, f, st, sf in ((1000, '0.413', '0.413', '0.024', '0.025'), (10000, '0.603', '0.603', '0.211', '0.213'),
                              (30000, '0.692', '0.692', '0.480', '0.482')):
        chk(res[tau][0][0], h)
        chk(res[tau][1], f)
        chk(res[tau][2][0], st)
        chk(res[tau][3], sf)
        # the quartiles shown in the table, and the formula inside each interquartile range
        for m, form in ((res[tau][0], res[tau][1]), (res[tau][2], res[tau][3])):
            cell = f'{half_up(m[0], 3)} [{half_up(m[1], 3)}, {half_up(m[2], 3)}]'
            print(f'      table cell: {cell}')
            assert m[1] <= Fr(form) <= m[2], (tau, cell, form)
            if cell not in page:
                missing.append(cell)
    # one query in isolation: lambda tau / (1 + lambda tau)
    for lam_tau, shown in ((Fr(1, 10), '0.091'), (Fr(10), '0.909')):
        chk(lam_tau / (1 + lam_tau), shown)
    return res


# ---------------------------------------------------------------------------- postings cache
def knapsack():
    print('\n5. A postings cache as a knapsack')
    # five terms: (name, share of term lookups f, list size in kilobytes)
    terms = [('the', Fr(30, 100), 900), ('jaguar', Fr(6, 100), 30), ('price', Fr(20, 100), 400), ('zinc', Fr(2, 100), 5),
             ('oil', Fr(12, 100), 120)]
    cap = 600
    by_ratio = sorted(terms, key=lambda x: -x[1] / x[2])
    by_freq = sorted(terms, key=lambda x: -x[1])
    def fill(order):
        room, got, names = cap, Fr(0), []
        for name, f, size in order:
            if size <= room:
                room -= size
                got += f
                names.append(name)
        return got, names
    g_ratio, n_ratio = fill(by_ratio)
    g_freq, n_freq = fill(by_freq)
    # brute force over all subsets: the true optimum
    best = max((sum(f for i, (_, f, sz) in enumerate(terms) if mask >> i & 1) for mask in range(32)
                if sum(sz for i, (_, f, sz) in enumerate(terms) if mask >> i & 1) <= cap))
    print(f'   by frequency / size: {n_ratio} -> {float(g_ratio):.2f}; by frequency: {n_freq} -> {float(g_freq):.2f}; '
          f'best subset {float(best):.2f}')
    assert [t[0] for t in by_ratio] == ['zinc', 'jaguar', 'oil', 'price', 'the']
    assert n_ratio == ['zinc', 'jaguar', 'oil', 'price'] and g_ratio == Fr(40, 100) == best and 5 + 30 + 120 + 400 == 555
    assert n_freq == ['price', 'oil', 'jaguar', 'zinc'] and g_freq == Fr(40, 100)
    # with room for 500 KB the two orders part
    cap = 500
    g_ratio, n_ratio = fill(by_ratio)
    g_freq, n_freq = fill(by_freq)
    assert n_ratio == ['zinc', 'jaguar', 'oil'] and g_ratio == Fr(20, 100)
    assert n_freq == ['price', 'jaguar', 'zinc'] and g_freq == Fr(28, 100)
    best500 = max((sum(f for i, (_, f, sz) in enumerate(terms) if mask >> i & 1) for mask in range(32)
                   if sum(sz for i, (_, f, sz) in enumerate(terms) if mask >> i & 1) <= cap))
    assert best500 == Fr(28, 100)
    # the fractional optimum (lists may be cut): fill by ratio and cut the first list that does not fit
    room, frac = Fr(cap), Fr(0)
    for name, f, size in by_ratio:
        take = min(room, size)
        frac += f * take / size
        room -= take
    assert frac == Fr(20, 100) + Fr(20, 100) * Fr(345, 400)
    chk(frac, '0.3725')
    assert 5 + 30 + 120 == 155 and 400 + 30 + 5 == 435
    for name, f, size in terms:
        print(f'      {name:7s} f = {float(f):.2f}, size {size:4d} KB, f/size = {float(f / size * 1000):.3f} per MB')
    chk(Fr(2, 100) / 5 * 1000, '4.0')
    chk(Fr(6, 100) / 30 * 1000, '2.0')
    chk(Fr(12, 100) / 120 * 1000, '1.0')
    chk(Fr(20, 100) / 400 * 1000, '0.5')
    chk(Fr(30, 100) / 900 * 1000, '0.33')


# ---------------------------------------------------------------------------- worked problems
def worked(che_out):
    print('\n6. Worked problems')
    # Problem 1: U = 10^6, s = 1: cache sizes for hit rates
    U = 10 ** 6
    HU = H(U, 1)
    chk(HU, '14.3927')
    chk(H(10000, 1) / HU, '0.680')
    chk(H(100, 1) / HU, '0.360')
    # smallest C with hit rate >= 1/2 and >= 0.9
    acc, C50, C90 = 0.0, None, None
    for i in range(1, U + 1):
        acc += 1 / i
        if C50 is None and acc >= 0.5 * HU:
            C50 = i
        if C90 is None and acc >= 0.9 * HU:
            C90 = i
    print(f'   U = 10^6, s = 1: half the requests need C = {C50}; nine tenths need C = {C90}')
    assert C50 == 749 and C90 == 237100, (C50, C90)
    chk(math.exp(0.5 * HU - 0.5772156649), '749')
    chk(math.exp(0.9 * HU - 0.5772156649), '237,100')
    # Problem 2: three queries, LRU with one entry and with two entries (exact Markov chain)
    p = [Fr(6, 11), Fr(3, 11), Fr(2, 11)]
    assert sum(p) == 1 and all(abs(float(x) - y) < 1e-15 for x, y in zip(p, probs(3, 1.0)))
    c1 = sum(x * x for x in p)
    assert c1 == Fr(49, 121)
    chk(c1, '0.405')
    # LRU with C = 2 of 3 items: stationary probability of ordered state (i most recent, j next)
    # pi(i, j) = p_i p_j / (1 - p_i): verified here against the chain's balance equations
    states = [(i, j) for i in range(3) for j in range(3) if i != j]
    pi = {st: p[st[0]] * p[st[1]] / (1 - p[st[0]]) for st in states}
    assert sum(pi.values()) == 1
    for (i, j) in states:                               # balance equations
        inflow = Fr(0)
        for (a, b) in states:
            for r in range(3):
                nxt = (a, b) if r == a else (r, a)      # a request for r puts r in front
                if nxt == (i, j):
                    inflow += pi[(a, b)] * p[r]
        assert inflow == pi[(i, j)], ((i, j), inflow, pi[(i, j)])
    hit2 = sum(pi[(i, j)] * (p[i] + p[j]) for (i, j) in states)
    print(f'   three queries 6/11, 3/11, 2/11: LRU C = 1 hit {float(c1):.4f}; C = 2 hit {float(hit2):.4f} = {hit2}; '
          f'static C = 1 {float(p[0]):.4f}, C = 2 {float(p[0] + p[1]):.4f}')
    assert hit2 == Fr(448, 605) and Fr(258, 605) + Fr(96, 484) + Fr(42, 363) == hit2
    chk(hit2, '0.740')
    chk(p[0], '0.545')
    chk(p[0] + p[1], '0.818')
    t, h = che([float(x) for x in p], 2)
    chk(h, '0.738')
    assert abs(h - float(hit2)) < 0.015
    t1, h1 = che([float(x) for x in p], 1)
    chk(h1, '0.390')
    assert abs(h1 - float(c1)) < 0.015
    chk(p[0] - c1, '0.140')
    # Problem 3: time to live for one query: 40 requests per hour, tau = 15 minutes; and 1 per day
    lam, tau = Fr(40), Fr(1, 4)
    chk(lam * tau / (1 + lam * tau), '0.909')
    chk(Fr(1, 24) * Fr(1, 4) / (1 + Fr(1, 24) * Fr(1, 4)), '0.010')
    mu = Fr(1, 2)                                        # result changes once in two hours on average
    chk(1 - (1 - math.exp(-float(mu * tau))) / float(mu * tau), '0.060')
    chk(1 - (1 - math.exp(-0.5 * 2)) / (0.5 * 2), '0.368')
    chk(40 * 2 / (1 + 40 * 2), '0.988')
    # Problem 4: cost of a query with two levels of cache
    h_r, cost_miss_all, cost_hit_r = Fr(45, 100), 120, 1
    h_p, saved = Fr(80, 100), 70                         # postings cached: 50 ms instead of 120
    plain = cost_miss_all
    with_r = h_r * cost_hit_r + (1 - h_r) * cost_miss_all
    with_both = h_r * cost_hit_r + (1 - h_r) * (h_p * (cost_miss_all - saved) + (1 - h_p) * cost_miss_all)
    chk(with_r, '66.45')
    chk(with_both, '35.65')
    chk(1 - with_both / plain, '0.70')


# ---------------------------------------------------------------------------- checks added in the fix round
def _betacf(a, b, x):
    """Continued fraction for the regularized incomplete beta function (modified Lentz)."""
    tiny, qab, qap, qam = 1e-300, a + b, a + 1, a - 1
    c, d = 1.0, 1 - qab * x / qap
    d = 1 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 1000):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1 + aa * d
        d = 1 / (d if abs(d) > tiny else tiny)
        c = 1 + aa / c
        c = c if abs(c) > tiny else tiny
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1 + aa * d
        d = 1 / (d if abs(d) > tiny else tiny)
        c = 1 + aa / c
        c = c if abs(c) > tiny else tiny
        de = d * c
        h *= de
        if abs(de - 1) < 1e-15:
            break
    return h


def t_two_sided_p(t, df):
    """Two-sided p-value of Student's t with df degrees of freedom: I_x(df/2, 1/2), x = df/(df + t^2)."""
    x = df / (df + t * t)
    a, b = df / 2, 0.5
    lbt = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)
    if x < (a + 1) / (a + b + 2):
        return math.exp(lbt) * _betacf(a, b, x) / a
    return 1 - math.exp(lbt) * _betacf(b, a, 1 - x) / b


def paired(a, b):
    """Paired t-test of a - b over the seeds: (mean difference, seeds with a > b, seeds with a < b, two-sided p)."""
    d = [float(x - y) for x, y in zip(a, b)]
    n = len(d)
    mean = math.fsum(d) / n
    sd = math.sqrt(math.fsum((x - mean) ** 2 for x in d) / (n - 1))
    t = mean / (sd / math.sqrt(n))
    return mean, sum(x > 0 for x in d), sum(x < 0 for x in d), t_two_sided_p(t, n - 1)


def fix_round_checks():
    print('\n7. Checks added in the fix round (per seed, paired t-tests over the 30 seeds, quartiles of the drift table)')
    # the t-test against a known value: t = 2.045 with 29 degrees of freedom is the two-sided 5% point
    assert abs(t_two_sided_p(2.04523, 29) - 0.05) < 1e-4
    # Yahoo! log of Cambazoglu et al. (2010, section 4.1): share distinct
    share = Fr(65100647, 130320176)
    print(f'   Yahoo! log: {float(share):.4f} distinct')
    assert half_up(100 * share, 0) == '50'
    if '| 50% |' not in page:
        missing.append('| 50% |')
    # every row: simulated ideal within 0.001 of the formula, simulated LRU within 0.001 of Che
    worst_s = max(abs(SIM_RES[k]['ideal'][0] - Fr(static_hit(100000, k[0], k[1]))) for k in SIM_RES)
    worst_c = max(abs(SIM_RES[k]['lru'][0] - Fr(CHE_OUT[k][1])) for k in SIM_RES)
    print(f'   largest gap, simulated ideal against formula {float(worst_s):.5f}; simulated LRU against Che {float(worst_c):.5f}')
    assert worst_s <= Fr(1, 1000) and worst_c <= Fr(1, 1000)
    # per-seed universals of the main simulation
    for s, rows in SIM_ROWS.items():
        for C in (100, 1000, 10000):
            ideal, lru, tr, sdc = (rows[(C, p)] for p in ('ideal', 'lru', 'trained', 'sdc'))
            assert all(i > x for i, x in zip(ideal, lru))                  # LRU below the ideal on every seed
            assert all(i > x for i, x in zip(ideal, sdc))
            above = sum(t > i for t, i in zip(tr, ideal))
            expect = {(1.0, 100): 1, (1.2, 100): 2}.get((s, C), 0)
            print(f'   s = {s}, C = {C:6d}: trained static above the ideal on {above} of 30 seeds')
            assert above == expect, (s, C, above)
    assert all(i > t for i, t in zip(SIM_ROWS[0.8][(10000, 'ideal')], SIM_ROWS[0.8][(10000, 'trained')]))
    between = [(s, C) for s in SIM_ROWS for C in (100, 1000, 10000)
               if SIM_RES[(s, C)]['lru'][0] < SIM_RES[(s, C)]['sdc'][0] < SIM_RES[(s, C)]['trained'][0]]
    print(f'   half and half between LRU and trained static in {len(between)} of 9 rows')
    assert len(between) == 8 and (1.2, 10000) not in between
    mean, w, l, p = paired(SIM_ROWS[1.2][(10000, 'sdc')], SIM_ROWS[1.2][(10000, 'trained')])
    print(f'   s = 1.2, C = 10,000, half and half against trained static: mean {mean:.4f}, higher on {w}, p = {p:.3g}')
    assert w == 30 and p < 1e-30
    # drift: quartiles shown in the table, and the paired comparisons the page states
    for m, rows in DRIFT_ROWS.items():
        for pol in ('trained', 'lru', 'sdc'):
            q = median_iqr(rows[pol])
            cell = f'{half_up(q[0], 3)} [{half_up(q[1], 3)}, {half_up(q[2], 3)}]'
            print(f'      m = {m:2d} {pol:7s} table cell: {cell}')
            if cell not in page:
                missing.append(cell)
    mean, w, l, p = paired(DRIFT_ROWS[5]['sdc'], DRIFT_ROWS[5]['trained'])
    print(f'   m = 5, half and half against trained static: mean {mean:.5f}, higher on {w}, lower on {l}, p = {p:.3f}')
    assert l == 21 and w == 9
    chk(-mean, '0.0004')
    chk(p, '0.93')
    for m in (20, 50):
        for other in ('trained', 'lru'):
            mean, w, l, p = paired(DRIFT_ROWS[m]['sdc'], DRIFT_ROWS[m][other])
            print(f'   m = {m}, half and half against {other}: mean {mean:.4f}, higher on {w}, p = {p:.3g}')
            assert w == 30 and p < 1e-15
    for m, wins in ((20, 29), (50, 30)):
        mean, w, l, p = paired(DRIFT_ROWS[m]['lru'], DRIFT_ROWS[m]['trained'])
        print(f'   m = {m}, LRU against trained static: mean {mean:.4f}, higher on {w}, p = {p:.3g}')
        assert w == wins and p < 1e-9
    mean, w, l, p = paired(DRIFT_ROWS[5]['trained'], DRIFT_ROWS[5]['lru'])
    print(f'   m = 5, trained static against LRU: higher on {w}')
    assert w == 28


if __name__ == '__main__':
    che_out = model()
    review_checks()
    res = simulate(che_out)
    assert_sim(res, che_out)
    drift()
    ttl()
    knapsack()
    worked(che_out)
    fix_round_checks()
    if page:
        print('\nstrings asserted but not found on the page:', sorted(set(missing)) or 'none')
        assert not missing, sorted(set(missing))
    else:
        print('\n(page not written yet: values asserted, page strings not checked)')
    print('all checks passed')
