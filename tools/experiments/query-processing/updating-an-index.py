"""Numbers for /library/updating-an-index.

Run from this directory, with either Python (system 3.13 or the repository's .venv 3.11; needs
only NLTK's Reuters corpus, no NumPy):

    NLTK_DATA_DIR=<dir with corpora/reuters> python updating-an-index.py

Cost measure throughout: postings written to disk (machine independent). A "flush" empties the
in-memory index of n postings. Strategies simulated, each by really merging lists of batches:

    no merge          every flush becomes its own on-disk index
    merge always      one on-disk index, rewritten at every flush (the auxiliary-index scheme)
    cascade           logarithmic merging as /library/index-construction counts it:
                      every intermediate result of a chain of pairwise merges is written
    one pass          logarithmic merging with the whole chain done as one multi-way merge
    tiered(r)         up to r - 1 indexes per level; the r-th arrival triggers one r-way merge
    leveled(r)        one index per level; each arrival is merged into it; the level moves up
                      when it reaches r times the size of an arrival

Sections
 1. the equal-flush model (flushes of exactly n postings, n = 1): simulated costs against the closed
    forms and bounds derived on the page, for every flush count j up to 4,096
 2. the LSM-tree's component sizes (O'Neil et al. 1996, Theorem 3.1), checked numerically
 3. the same strategies on Reuters-21578, stories arriving in order, n = 10,000 postings
 4. deletions: the single-index reclaim rule (exact), and a seeded simulation of updates under
    logarithmic merging with a reclaim threshold (30 seeds, median and interquartile range)
 5. worked problems
 6. further checks (appended): the seek arithmetic, the postings left in memory, the leveled rows by
    level, and the deletion rows over all 30 seeds with a sign test

Every number the page shows is asserted here, and chk() also asserts that the string appears on
the page.
"""
import math
import os
import random
import sys
from fractions import Fraction as Fr

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'indexing'))
PAGE = os.path.join(ROOT, 'app', 'content', 'library', 'updating-an-index.md')
page = open(PAGE, encoding='utf-8').read() if os.path.exists(PAGE) else ''
missing = []
STASH = {}                                        # results kept for the checks of section 6


def half_up(x, places):
    """Round a Fraction half up at the given number of decimals; returns the string."""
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
    """Median and quartiles by linear interpolation (numpy.percentile's default), exactly."""
    c = sorted(Fr(x) for x in xs)

    def quant(q):
        pos = Fr(len(c) - 1) * q
        lo = math.floor(pos)
        hi = min(lo + 1, len(c) - 1)
        return c[lo] + (pos - lo) * (c[hi] - c[lo])
    return quant(Fr(1, 2)), quant(Fr(1, 4)), quant(Fr(3, 4))


# ---------------------------------------------------------------------------- the simulator
class Sim:
    """Keeps the on-disk indexes as lists of batch numbers. A batch is one flush's postings.
    sizes[b] is the number of postings in batch b; writes[b] counts how often it was written."""

    def __init__(self, strategy, r=2):
        self.strategy, self.r = strategy, r
        self.sizes, self.writes = [], []
        self.levels = {}          # level -> list of indexes (each a list of batches), oldest first
        self.cost = 0             # postings written so far
        self.flushes = 0
        self.count = {}           # leveled: arrivals merged into each level since it last moved up

    def _write(self, batches):
        for b in batches:
            self.writes[b] += 1
        self.cost += sum(self.sizes[b] for b in batches)

    def n_indexes(self):
        return sum(len(v) for v in self.levels.values())

    def flush(self, size):
        b = len(self.sizes)
        self.sizes.append(size)
        self.writes.append(0)
        self.flushes += 1
        cur = [b]
        L, s, r = self.levels, self.strategy, self.r
        if s == 'nomerge':
            self._write(cur)
            L.setdefault(0, []).append(cur)
        elif s == 'always':
            cur = (L[0][0] if L.get(0) else []) + cur
            self._write(cur)
            L[0] = [cur]
        elif s == 'cascade':                      # Figure 4.7 of Manning et al. (2008), every Z written
            lvl = 0
            if not L.get(0):
                self._write(cur)                  # written as I_0
            while L.get(lvl):
                cur = L[lvl].pop() + cur
                self._write(cur)                  # the temporary index Z_{lvl+1}
                lvl += 1
            L[lvl] = [cur]
        elif s == 'tiered':                       # one pass: gather every full level, write once
            lvl = 0
            while len(L.get(lvl, [])) == r - 1:
                cur = [x for idx in L[lvl] for x in idx] + cur
                L[lvl] = []
                lvl += 1
            self._write(cur)
            L.setdefault(lvl, []).append(cur)
        elif s == 'leveled':                      # one pass; level lvl holds < r arrivals of level size
            lvl = 0
            while True:
                have = L.get(lvl, [])
                arrivals = self.count.get(lvl, 0)
                cur = (have[0] if have else []) + cur
                if arrivals + 1 == r:             # the level is full: it moves up, unwritten here
                    L[lvl] = []
                    self.count[lvl] = 0
                    lvl += 1
                else:
                    self.count[lvl] = arrivals + 1
                    self._write(cur)
                    L[lvl] = [cur]
                    break
        else:
            raise ValueError(s)


def hist_big(strategy, J):
    """Cost of each of J unit flushes with a ratio larger than J."""
    sim, out = Sim(strategy, J + 1), []
    for _ in range(J):
        before = sim.cost
        sim.flush(1)
        out.append(sim.cost - before)
    return out


def trailing_zeros(f, r):
    v = 0
    while f % r == 0:
        f //= r
        v += 1
    return v, f % r                               # (v, lowest nonzero digit)


def digits(f, r):
    out = []
    while f:
        out.append(f % r)
        f //= r
    return out


def ilog(j, r):
    """floor(log_r j) in integers."""
    e = 0
    while r ** (e + 1) <= j:
        e += 1
    return e


# ---------------------------------------------------------------------------- 1. equal-flush model
def unit_model():
    print('1. Unit model: flushes of exactly n postings (n = 1), every j up to 4,096')
    J = 4096
    runs = {('nomerge', 2): None, ('always', 2): None, ('cascade', 2): None,
            ('tiered', 2): None, ('leveled', 2): None, ('tiered', 4): None, ('leveled', 4): None,
            ('tiered', 10): None, ('leveled', 10): None}
    hist = {}
    for (s, r) in runs:
        sim = Sim(s, r)
        tot, idx, per = [], [], []
        for f in range(1, J + 1):
            before = sim.cost
            sim.flush(1)
            c = sim.cost - before
            per.append(c)
            tot.append(sim.cost)
            idx.append(sim.n_indexes())
            v2, _ = trailing_zeros(f, 2)
            vr, d = trailing_zeros(f, r)
            # ---- cost of flush f, closed forms of the page
            if s == 'nomerge':
                assert c == 1 and idx[-1] == f
            elif s == 'always':
                assert c == f and idx[-1] == 1 and sim.cost == f * (f + 1) // 2
            elif s == 'cascade':
                assert c == (1 if v2 == 0 else 2 ** (v2 + 1) - 2)
                assert sim.cost == (f + 1) // 2 + sum(2 ** i * (f // 2 ** i) for i in range(1, 14))
                assert sim.cost <= (f + 1) // 2 + f * ilog(f, 2)
                assert idx[-1] == bin(f).count('1')
                assert max(sim.writes) <= ilog(f, 2) + 1
            elif s == 'tiered':
                assert c == r ** vr
                assert sim.cost == f + (r - 1) * sum(r ** (i - 1) * (f // r ** i) for i in range(1, 14))
                assert Fr(sim.cost) <= f * (1 + Fr(r - 1, r) * ilog(f, r))
                assert idx[-1] == sum(digits(f, r))
                assert idx[-1] <= (r - 1) * (ilog(f, r) + 1)
                assert max(sim.writes) <= ilog(f, r) + 1
            elif s == 'leveled':
                assert c == d * r ** vr == f % r ** (vr + 1)
                assert Fr(sim.cost) <= Fr(r, 2) * f * (ilog(f, r) + 1)
                assert idx[-1] == sum(1 for x in digits(f, r) if x)
                assert idx[-1] <= ilog(f, r) + 1
                assert max(sim.writes) <= (r - 1) * (ilog(f, r) + 1)
            if s in ('tiered', 'leveled') and r == 2:
                assert c == 2 ** v2                                   # the two coincide at r = 2
        hist[(s, r)] = (tot, idx, per)
        # ---- totals at powers of r
        for kk in range(1, 13):
            j = r ** kk
            if j > J:
                break
            if s == 'cascade':
                assert Fr(tot[j - 1]) == j * (kk + Fr(1, 2))          # the closed form of /library/index-construction
            if s == 'tiered':
                assert Fr(tot[j - 1]) == j * (Fr(r - 1, r) * kk + 1)
            if s == 'leveled':
                assert Fr(tot[j - 1]) == j * (Fr(r - 1, 2) * kk + 1)
    # the page's table of the first eight flushes
    casc, onep = hist[('cascade', 2)][2], hist[('tiered', 2)][2]
    assert casc[:8] == [1, 2, 1, 6, 1, 2, 1, 14] and onep[:8] == [1, 2, 1, 4, 1, 2, 1, 8]
    assert sum(casc[:8]) == 28 and sum(onep[:8]) == 20 and sum(range(1, 9)) == 36
    print('   first eight flushes: cascade', casc[:8], 'total 28; one pass', onep[:8], 'total 20; merge always 36')
    # table at j = 1,024 and j = 4,096
    print('   writes per posting W(j)/(jn), largest and mean number of indexes over flushes 1..j')
    for j in (64, 1024, 4096):
        print(f'   j = {j}')
        for (s, r), (tot, idx, _) in hist.items():
            print(f'      {s:8s} r={r:2d}: W/(jn) = {tot[j - 1] / j:8.3f}   max indexes {max(idx[:j]):5d}   '
                  f'mean {sum(idx[:j]) / j:7.3f}')
    j = 1024
    T = hist
    chk(Fr(T[('always', 2)][0][j - 1], j), '512.5')
    chk(Fr(T[('cascade', 2)][0][j - 1], j), '10.5')
    chk(Fr(T[('tiered', 2)][0][j - 1], j), '6.0')
    chk(Fr(T[('tiered', 4)][0][j - 1], j), '4.75')
    chk(Fr(T[('leveled', 4)][0][j - 1], j), '8.5')
    chk(Fr(T[('tiered', 10)][0][j - 1], j), '3.654')
    chk(Fr(T[('leveled', 10)][0][j - 1], j), '14.287')
    for key, mx, mean in ((('tiered', 2), 10, '5.001'), (('tiered', 4), 15, '7.501'), (('leveled', 4), 5, '3.751'),
                          (('tiered', 10), 27, '13.325'), (('leveled', 10), 3, '2.697')):
        assert max(T[key][1][:j]) == mx, (key, max(T[key][1][:j]))
        chk(Fr(sum(T[key][1][:j]), j), mean)
    assert max(T[('cascade', 2)][1][:j]) == 10
    # the two families reach the two extremes when the ratio exceeds the number of flushes
    for s, ext in (('tiered', 'nomerge'), ('leveled', 'always')):
        assert hist_big(s, J) == hist[(ext, 2)][2]
    # trade-off points for the figure: (ratio, writes per posting, mean indexes) at j = 1,024
    trade = {}
    for s in ('tiered', 'leveled'):
        pts = []
        for r in (2, 3, 4, 6, 8, 10, 16, 32):
            sim = Sim(s, r)
            tot_idx = 0
            for _ in range(1024):
                sim.flush(1)
                tot_idx += sim.n_indexes()
            pts.append((r, sim.cost / 1024, tot_idx / 1024))
        trade[s] = pts
    import json
    os.makedirs(os.path.join(HERE, 'data'), exist_ok=True)
    with open(os.path.join(HERE, 'data', 'updating-an-index-tradeoff.json'), 'w', encoding='utf-8') as fh:
        json.dump(trade, fh, separators=(',', ':'))
    # mean number of indexes for j = 2^k - 1 flushes: k 2^(k-1) / (2^k - 1)
    for kk in range(1, 13):
        j = 2 ** kk - 1
        assert Fr(sum(hist[('tiered', 2)][1][:j]), j) == Fr(kk * 2 ** (kk - 1), j)
    # worked example in the text: flush 12 and flush 72
    assert casc[11] == 6 and onep[11] == 4 and trailing_zeros(12, 2)[0] == 2
    assert trailing_zeros(72, 2)[0] == 3 and onep[71] == 8 and casc[71] == 14
    assert hist[('tiered', 4)][2][11] == 4 and hist[('tiered', 4)][2][15] == 16 and hist[('leveled', 4)][2][11] == 12
    assert hist[('leveled', 4)][2][15] == 16 and hist[('leveled', 4)][2][7] == 8
    return hist


# ---------------------------------------------------------------------------- 2. LSM-tree
def lsm():
    print('\n2. LSM-tree component sizes (O\'Neil et al. 1996, eq. 3.8: H = (2R/Sp)(sum r_i + K - 1/2))')

    def h(rs):                                    # H in units of 2R/Sp
        return math.fsum(rs) + len(rs) - 0.5
    rng = random.Random(1)
    worse = 0
    for _ in range(20000):
        K = rng.randint(2, 6)
        rho = 10 ** rng.uniform(1, 6)
        logs = [rng.random() for _ in range(K)]
        tot = math.fsum(logs)
        rs = [rho ** (x / tot) for x in logs]     # ratios with product rho
        assert abs(math.prod(rs) / rho - 1) < 1e-9
        assert h(rs) >= h([rho ** (1 / K)] * K) - 1e-9
        worse += 1
    print(f'   {worse:,} random ratio vectors with a fixed product: none beats equal ratios (AM-GM)')
    rho = 1000
    chk(h([10, 10, 10]), '32.5')
    chk(h([100, 5, 2]), '109.5')
    chk(h([20, 10, 5]), '37.5')
    chk(h([1000]), '1,000.5')
    chk(h([rho ** 0.5] * 2), '64.75')
    for K in range(1, 12):
        print(f'   rho = 1000, K = {K}: r = {rho ** (1 / K):8.3f}, H/(2R/Sp) = {h([rho ** (1 / K)] * K):9.3f}')
    best = min(range(1, 30), key=lambda K: h([rho ** (1 / K)] * K))
    assert best == 5
    chk(rho ** (1 / 5), '3.98')
    chk(h([rho ** (1 / 5)] * 5), '24.41')
    chk(h([rho ** (1 / 4)] * 4), '25.99')
    chk(h([rho ** (1 / 6)] * 6), '24.47')
    # the continuous optimum: minimize (r + 1)/ln r, i.e. r (ln r - 1) = 1
    lo, hi = 3.0, 4.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if mid * (math.log(mid) - 1) < 1:
            lo = mid
        else:
            hi = mid
    chk(lo, '3.59')
    chk(math.log(rho) / math.log(lo), '5.4')
    # Example 3.3's two ratios of the paper are cited, not recomputed


# ---------------------------------------------------------------------------- 3. Reuters
def reuters():
    print('\n3. Reuters-21578, stories in order, n = 10,000 postings in memory')
    from reuters_data import documents
    docs = documents()
    lens = [len(set(toks)) for _, toks in docs]
    P = sum(lens)
    assert len(docs) == 10788 and P == 725793
    out = {}
    for n in (10000, 50000):
        res = {}
        for (s, r) in (('nomerge', 2), ('always', 2), ('cascade', 2), ('tiered', 2), ('tiered', 4), ('leveled', 4),
                       ('tiered', 10), ('leveled', 10)):
            sim = Sim(s, r)
            mem, series, counts = 0, [], []
            for ln in lens:
                mem += ln
                if mem >= n:
                    sim.flush(mem)
                    mem = 0
                series.append(sim.cost)
                counts.append(sim.n_indexes())
            res[(s, r)] = dict(cost=sim.cost, flushes=sim.flushes, max=max(counts),
                               mean=Fr(sum(counts), len(counts)), final=counts[-1], maxw=max(sim.writes),
                               series=series, counts=counts, left=mem)
        out[n] = res
        print(f'   n = {n}: {res[("always", 2)]["flushes"]} flushes, {res[("always", 2)]["left"]} postings left in memory')
        for key, v in res.items():
            print(f'      {key[0]:8s} r={key[1]:2d}: written {v["cost"]:>10,} = {v["cost"] / P:6.2f} P; indexes max {v["max"]:3d} '
                  f'mean {float(v["mean"]):6.2f} final {v["final"]:3d}; most writes of one posting {v["maxw"]}')
    R = out[10000]
    assert R[('always', 2)]['flushes'] == 72
    STASH['reuters'] = out
    chk(Fr(R[('always', 2)]['cost'], 10 ** 6), '26.4')            # the figures of /library/index-construction
    chk(Fr(R[('cascade', 2)]['cost'], 10 ** 6), '4.47')
    chk(Fr(R[('tiered', 2)]['cost'], 10 ** 6), '2.78')
    chk(Fr(R[('tiered', 4)]['cost'], 10 ** 6), '2.23')
    chk(Fr(R[('leveled', 4)]['cost'], 10 ** 6), '3.78')
    chk(Fr(R[('tiered', 10)]['cost'], 10 ** 6), '1.36')
    chk(Fr(R[('leveled', 10)]['cost'], 10 ** 6), '6.02')
    chk(Fr(R[('nomerge', 2)]['cost'], 10 ** 6), '0.72')
    chk(Fr(R[('always', 2)]['cost'], P), '36.4')
    chk(Fr(R[('cascade', 2)]['cost'], P), '6.2')
    chk(Fr(R[('tiered', 2)]['cost'], P), '3.8')
    chk(Fr(R[('tiered', 4)]['cost'], P), '3.1')
    chk(Fr(R[('leveled', 4)]['cost'], P), '5.2')
    chk(Fr(R[('tiered', 10)]['cost'], P), '1.9')
    chk(Fr(R[('leveled', 10)]['cost'], P), '8.3')
    for key, mx, mean in ((('nomerge', 2), 72, '36.0'), (('always', 2), 1, '1.0'), (('cascade', 2), 6, '2.9'),
                          (('tiered', 2), 6, '2.9'), (('tiered', 4), 9, '4.3'), (('leveled', 4), 3, '2.2'),
                          (('tiered', 10), 15, '7.6'), (('leveled', 10), 2, '1.7')):
        assert R[key]['max'] == mx, (key, R[key]['max'])
        chk(R[key]['mean'], mean)
    assert R[('tiered', 2)]['counts'] == R[('cascade', 2)]['counts']
    # the bounds of the page hold on real (unequal) flushes too
    j = 72
    assert R[('cascade', 2)]['maxw'] <= ilog(j, 2) + 1 == 7 and R[('tiered', 2)]['maxw'] <= 7
    assert R[('tiered', 4)]['maxw'] <= ilog(j, 4) + 1 == 4 and R[('tiered', 10)]['maxw'] <= 2
    # predictions from the equal-flush model at j = 72 (flushes are close to n postings each)
    hist_cost = {}
    for (s, r) in (('cascade', 2), ('tiered', 2), ('tiered', 4), ('leveled', 4), ('tiered', 10), ('leveled', 10)):
        sim = Sim(s, r)
        for _ in range(72):
            sim.flush(1)
        hist_cost[(s, r)] = sim.cost
    print('   unit-model predictions at j = 72 (in units of n):', hist_cost)
    assert hist_cost[('cascade', 2)] == 36 + sum(2 ** i * (72 // 2 ** i) for i in range(1, 8)) == 444
    assert hist_cost[('tiered', 2)] == 72 + sum(2 ** (i - 1) * (72 // 2 ** i) for i in range(1, 8)) == 276
    assert hist_cost[('tiered', 4)] == 222 and hist_cost[('leveled', 4)] == 376
    assert hist_cost[('tiered', 10)] == 135 and hist_cost[('leveled', 10)] == 598
    mean_flush = Fr(P - R[('always', 2)]['left'], 72)
    chk(mean_flush, '10,065')
    chk(444 * mean_flush / 10 ** 6, '4.47')
    chk(276 * mean_flush / 10 ** 6, '2.78')
    chk(222 * mean_flush / 10 ** 6, '2.23')
    chk(376 * mean_flush / 10 ** 6, '3.78')
    R5 = out[50000]
    chk(Fr(R5[('always', 2)]['cost'], 10 ** 6), '5.3')
    chk(Fr(R5[('cascade', 2)]['cost'], 10 ** 6), '2.1')
    chk(Fr(R5[('tiered', 2)]['cost'], 10 ** 6), '1.6')
    # data for the figure
    import json
    os.makedirs(os.path.join(HERE, 'data'), exist_ok=True)
    step = 12
    fig = {'P': P, 'n': 10000, 'x': list(range(1, len(lens) + 1))[::step],
           'series': {f'{s}-{r}': v['series'][::step] for (s, r), v in R.items()},
           'counts': {f'{s}-{r}': v['counts'][::step] for (s, r), v in R.items()}}
    with open(os.path.join(HERE, 'data', 'updating-an-index.json'), 'w', encoding='utf-8') as f:
        json.dump(fig, f, separators=(',', ':'))
    return P


# ---------------------------------------------------------------------------- 4. deletions
def reclaim_single(L, delta, updates):
    """One on-disk index of L live postings. Each update kills one posting and appends its
    replacement (1 write). When dead / (live + dead) reaches delta, the index is rewritten."""
    dead, writes, peak = 0, 0, 0
    for _ in range(updates):
        dead += 1
        writes += 1                               # the new version
        peak = max(peak, L + dead)
        if Fr(dead, L + dead) >= delta:
            writes += L                           # rewrite the live postings
            dead = 0
    return Fr(writes, updates), Fr(peak, L)


def reclaim_segments(seed, L, n, delta, updates, warm):
    """Documents of one posting each. L live documents; each update replaces a uniformly random
    live document. Buffer of n; one-pass logarithmic merging on the flush counter; a merge drops
    the dead documents of the indexes it reads. The initial collection is a base index that the
    ordinary merges leave alone. Rule: after a flush, if dead / (live + dead) over the whole
    on-disk index is at least delta, everything is rewritten into one index, which becomes the
    new base (delta = None: never). Returns, measured after the warm-up:
    writes per update; the dead share of the on-disk postings averaged over time (sum of dead
    over sum of live + dead, sampled after every update); the largest number of indexes."""
    rng = random.Random(seed)
    TOP = 99                                      # the initial collection sits above every level used
    first = {'live': set(range(L)), 'dead': 0}
    segs = {TOP: first}
    live = list(range(L))
    where = dict.fromkeys(live, first)            # live doc -> its index (None = still in memory)
    mem = set()
    nxt = L
    disk_live, disk_dead = L, 0
    writes = dead_sum = size_sum = 0
    max_idx = 0
    for u in range(updates + warm):
        i = rng.randrange(L)
        old = live[i]
        seg = where.pop(old)
        if seg is None:
            mem.discard(old)                      # replaced before it reached disk
        else:
            seg['live'].discard(old)
            seg['dead'] += 1
            disk_live -= 1
            disk_dead += 1
        live[i] = nxt
        where[nxt] = None
        mem.add(nxt)
        nxt += 1
        if len(mem) >= n:
            cur = {'live': mem, 'dead': 0}
            disk_live += len(mem)
            mem = set()
            lvl = 0
            while lvl in segs:                    # one pass over the chain of full levels
                old_seg = segs.pop(lvl)
                cur['live'] |= old_seg['live']
                disk_dead -= old_seg['dead']      # dead postings are dropped by the merge
                lvl += 1
            w = len(cur['live'])
            segs[lvl] = cur
            if delta is not None and Fr(disk_dead, disk_live + disk_dead) >= delta:
                allv = set()
                for sg in segs.values():
                    allv |= sg['live']
                cur = {'live': allv, 'dead': 0}
                segs = {TOP: cur}
                disk_dead = 0
                w += len(allv)
            for d in cur['live']:
                where[d] = cur
            if u >= warm:
                writes += w
        if u >= warm:
            dead_sum += disk_dead
            size_sum += disk_live + disk_dead
            max_idx = max(max_idx, len(segs))
    assert disk_live == sum(len(sg['live']) for sg in segs.values())
    assert disk_dead == sum(sg['dead'] for sg in segs.values())
    return Fr(writes, updates), Fr(dead_sum, size_sum), max_idx


def deletions():
    print('\n4. Deletions')
    print('   single index, rewrite when the dead share reaches delta: writes per update against 1 + (1 - delta)/delta')
    L = 36000
    for delta, shown_w, shown_s in ((Fr(1, 10), '10.0', '1.11'), (Fr(1, 5), '5.0', '1.25'), (Fr(1, 3), '3.0', '1.50'),
                                    (Fr(1, 2), '2.0', '2.00')):
        cyc = int(delta / (1 - delta) * L)        # updates per cycle
        assert Fr(cyc) == delta / (1 - delta) * L
        w, space = reclaim_single(L, delta, 30 * cyc)
        assert w == 1 + (1 - delta) / delta and space == 1 / (1 - delta)
        chk(w, shown_w)
        chk(space, shown_s)
        print(f'      delta = {float(delta):.3f}: {float(w):.3f} writes per update, peak size {float(space):.3f} L (exact)')
    print('   seeded simulation: L = 20,000 one-posting documents, n = 200, one-pass logarithmic merging,')
    print('   100,000 updates measured after 50,000 of warm-up, seeds 1..30; median [Q1, Q3]')
    L, n, UPD, WARM = 20000, 200, 100000, 50000
    seeds = range(1, 31)
    table = {}
    for delta in (None, Fr(1, 10), Fr(1, 5), Fr(1, 3), Fr(1, 2)):
        rows = [reclaim_segments(s, L, n, delta, UPD, WARM) for s in seeds]
        STASH.setdefault('seeds', {})[delta] = rows
        w = median_iqr([x[0] for x in rows])
        dshare = median_iqr([x[1] for x in rows])
        mx = max(x[2] for x in rows)
        table[delta] = (w, dshare, mx)
        print(f'      delta = {"never" if delta is None else f"{float(delta):.3f}"}: writes/update {float(w[0]):.3f} '
              f'[{float(w[1]):.3f}, {float(w[2]):.3f}]; dead share {float(dshare[0]):.4f} '
              f'[{float(dshare[1]):.4f}, {float(dshare[2]):.4f}]; most indexes {mx}'
              + ('' if delta is None else f'; single-index rule 1/delta = {float(1 / delta):.2f}'))
    for delta, sw, lo, hi, sd, mx in ((None, '3.90', '3.90', '3.90', '0.645', 10), (Fr(1, 10), '10.68', '10.68', '10.68', '0.056', 4),
                                      (Fr(1, 5), '6.20', '6.20', '6.20', '0.114', 5), (Fr(1, 3), '4.84', '4.84', '4.84', '0.205', 6),
                                      (Fr(1, 2), '4.09', '4.08', '4.09', '0.335', 7)):
        chk(table[delta][0][0], sw)
        assert half_up(table[delta][0][1], 2) == lo and half_up(table[delta][0][2], 2) == hi
        assert table[delta][0][2] - table[delta][0][1] < Fr(1, 100)     # interquartile range under 0.01 writes
        chk(table[delta][1][0], sd)
        assert table[delta][2] == mx
        # the interquartile range of the dead share is under 0.001 in every row
        assert table[delta][1][2] - table[delta][1][1] < Fr(1, 1000)
    # with no threshold the dead share has not settled: it is higher in a much later window (seed 1)
    early = reclaim_segments(1, L, n, None, 50000, 50000)[1]
    late = reclaim_segments(1, L, n, None, 50000, 400000)[1]
    print(f'      no threshold, seed 1: dead share over updates 50,001-100,000 {float(early):.3f}, '
          f'over 400,001-450,000 {float(late):.3f}')
    chk(early, '0.639')
    chk(late, '0.701')
    return table


# ---------------------------------------------------------------------------- 5. worked problems
def worked():
    print('\n5. Worked problems')
    # Problem 1: flushes 1..100, n = 1, one pass and cascade, exact totals from the closed forms
    j = 100
    casc = (j + 1) // 2 + sum(2 ** i * (j // 2 ** i) for i in range(1, 8))
    onep = j + sum(2 ** (i - 1) * (j // 2 ** i) for i in range(1, 8))
    terms_c = [2 ** i * (j // 2 ** i) for i in range(1, 7)]
    terms_o = [2 ** (i - 1) * (j // 2 ** i) for i in range(1, 7)]
    assert terms_c == [100, 100, 96, 96, 96, 64] and terms_o == [50, 50, 48, 48, 48, 32]
    assert casc == 602 and onep == 376 and j * (j + 1) // 2 == 5050
    for s, want in (('cascade', 602), ('tiered', 376), ('always', 5050)):
        sim = Sim(s, 2)
        for _ in range(j):
            sim.flush(1)
        assert sim.cost == want
        if s == 'tiered':
            assert sim.n_indexes() == 3 and bin(100) == '0b1100100'
    chk(Fr(602, 100), '6.02')
    chk(Fr(376, 100), '3.76')
    assert ilog(100, 2) == 6 and 50 + 100 * 6 == 650 and 100 * (1 + Fr(6, 2)) == 400
    # Problem 2: T = 10^9, n = 10^6 -> j = 1000 flushes, ratio 2, 4, 10
    j = 1000
    rows = {}
    for (s, r) in (('tiered', 2), ('tiered', 4), ('leveled', 4), ('tiered', 10), ('leveled', 10)):
        sim = Sim(s, r)
        mx = 0
        for _ in range(j):
            sim.flush(1)
            mx = max(mx, sim.n_indexes())
        rows[(s, r)] = (Fr(sim.cost, j), mx, sim.n_indexes())
        print(f'   problem 2: {s} r={r}: {float(Fr(sim.cost, j)):.3f} writes per posting, at most {mx} indexes, {sim.n_indexes()} at the end')
    chk(rows[('tiered', 2)][0], '5.060')
    chk(rows[('tiered', 4)][0], '3.790')
    chk(rows[('leveled', 4)][0], '7.560')
    chk(rows[('tiered', 10)][0], '3.700')
    chk(rows[('leveled', 10)][0], '14.500')
    assert [rows[k][1] for k in (('tiered', 2), ('tiered', 4), ('leveled', 4), ('tiered', 10), ('leveled', 10))] == [9, 14, 5, 27, 3]
    assert digits(1000, 4) == [0, 2, 2, 3, 3] and sum(digits(1000, 4)) == 10 and bin(1000).count('1') == 6
    assert rows[('tiered', 4)][2] == 10 and rows[('leveled', 4)][2] == 4 and rows[('tiered', 2)][2] == 6
    chk(Fr(1001, 2), '500.5')
    # Problem 3: deletions, delta = 1/4
    d = Fr(1, 4)
    assert (1 - d) / d == 3 and 1 / (1 - d) == Fr(4, 3)
    chk(1 / (1 - d), '1.33')
    w, space = reclaim_single(30000, d, 100000)
    assert Fr(1, 3) * 30000 == 10000
    assert w == 4 and space == Fr(4, 3)
    # idf error from dead postings: df counts dead too. N live 1,000,000, df live 1,000; dead share 1/4 uniform
    # reported N' = N/(1-d), df' = df/(1-d): ratio unchanged; if the term's documents are updated twice as often...
    N_live, df_live = 10 ** 6, 1000
    dead_all = Fr(1, 3) * N_live                       # dead share 1/4 of the total
    assert dead_all / (N_live + dead_all) == d
    idf_true = math.log10(N_live / df_live)
    idf_same = math.log10(float((N_live + dead_all) / (df_live + Fr(1, 3) * df_live)))
    assert abs(idf_true - idf_same) < 1e-12
    dead_term = 1000                                   # the term's documents were all replaced once: 1,000 dead postings
    idf_skew = math.log10(float((N_live + dead_all) / (df_live + dead_term)))
    chk(idf_true, '3.000')
    chk(idf_skew, '2.824')
    chk(-math.log10(2 / 3), '0.176')
    assert abs((idf_skew - idf_true) - math.log10(2 / 3)) < 1e-12
    # Problem 4: LSM ratios
    chk(2 * (3 * (1 + 10) - 0.5), '65')
    chk(2 * ((100 + 5 + 2) + 3 - 0.5), '219')


# ---------------------------------------------------------------------------- 6. further checks (fix round)
def further():
    """Values the page states that sections 1-5 print but did not assert (appended; earlier output unchanged)."""
    print('\n6. Further checks')
    # the seek arithmetic, from the 2007 figures (5 ms a seek, 2e-8 s a byte) that index-construction quotes
    seek, per_byte = Fr(5, 1000), Fr(2, 10 ** 8)
    chk(seek / per_byte / 1000, '250')                # kilobytes transferred in one seek
    assert 300 * 4 == 1200
    chk(1200, '1,200')
    chk(seek / (1200 * per_byte), '208')
    print(f'   one seek = {float(seek / per_byte / 1000):.0f} KB of transfer = {float(seek / (1200 * per_byte)):.1f} x 1,200 bytes')
    # Reuters: postings left in memory at the end, and the ratio-10 rows of the equal-flush model
    R, R5 = STASH['reuters'][10000], STASH['reuters'][50000]
    chk(R[('always', 2)]['left'], '1,145')
    chk(R5[('always', 2)]['left'], '24,658')
    mean_flush = Fr(725793 - R[('always', 2)]['left'], 72)
    chk(135 * mean_flush / 10 ** 6, '1.36')
    chk(598 * mean_flush / 10 ** 6, '6.02')
    sim, by_level = Sim('leveled', 10), {}
    for f in range(1, 73):
        before = sim.cost
        sim.flush(1)
        v, _ = trailing_zeros(f, 10)
        by_level[v] = by_level.get(v, 0) + sim.cost - before
    assert sim.cost == 598 and by_level == {0: 318, 1: 280}
    chk(by_level[0], '318')
    chk(by_level[1], '280')
    print(f'   leveled r=10, 72 equal flushes: {by_level[0]} units rewriting level 0, {by_level[1]} rewriting level 1')
    # deletions: over all 30 seeds the rows are disjoint, and a sign test on each adjacent pair
    rows = STASH['seeds']
    order = [Fr(1, 10), Fr(1, 5), Fr(1, 3), Fr(1, 2), None]          # rising threshold
    for lo, hi in zip(order, order[1:]):
        wl, wh = [x[0] for x in rows[lo]], [x[0] for x in rows[hi]]
        dl, dh = [x[1] for x in rows[lo]], [x[1] for x in rows[hi]]
        assert min(wl) > max(wh) and max(dl) < min(dh)           # disjoint ranges over all seeds
        assert all(a > b for a, b in zip(wl, wh)) and all(a < b for a, b in zip(dl, dh))
    for d in order:
        assert len({x[2] for x in rows[d]}) == 1                  # most segments the same in every seed
    p = 2 * Fr(1, 2) ** 30                                        # two-sided sign test, 30 of 30
    assert p == Fr(1, 2 ** 29)
    for shown in ('2^{-29}', '2 \\times 10^{-9}'):
        if shown not in page:
            missing.append(shown)
    chk(p * 10 ** 9, '2')
    print(f'   deletion rows disjoint over all 30 seeds; sign test p = 2^-29 = {float(p):.2e}')


if __name__ == '__main__':
    unit_model()
    lsm()
    reuters()
    deletions()
    worked()
    further()
    if page:
        print('\nstrings asserted but not found on the page:', sorted(set(missing)) or 'none')
        assert not missing, sorted(set(missing))
    else:
        print('\n(page not written yet: values asserted, page strings not checked)')
    print('all checks passed')
